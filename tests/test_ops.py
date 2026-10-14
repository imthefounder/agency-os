"""Keeping the lights on: the supervisor, the throttle, and the archive.

Nothing in here talks to a provider, and nothing in here touches the real
journal: retention is exercised against a throwaway tree with backdated
timestamps, which is the only honest way to test a policy measured in days.
"""
import json
import os
import pathlib
import socket
import sys
import tempfile
import threading
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("AGENCY_OFFLINE", "1")
os.environ.setdefault("NO_COLOR", "1")

from kernel import retention as ret                                # noqa: E402
from kernel import supervisor as sup                               # noqa: E402
from kernel import throttle as thr                                 # noqa: E402
from kernel.config import Config                                   # noqa: E402


class TestThrottle(unittest.TestCase):
    """Wide fan-out must be fast without being rude to the provider."""

    def test_disabled_limiter_never_waits(self):
        lim = thr.RateLimiter(enabled=False)
        started = time.time()
        for _ in range(40):
            lim.acquire("deepseek")
        self.assertLess(time.time() - started, 0.5)

    def test_tokens_are_metred_per_lane(self):
        lim = thr.RateLimiter(rate=4.0, burst=1, global_rate=100.0, max_wait=5.0)
        started = time.time()
        for _ in range(4):
            lim.acquire("lane-a")
        self.assertGreaterEqual(time.time() - started, 0.5)

    def test_a_penalty_cools_only_the_lane_that_earned_it(self):
        lim = thr.RateLimiter(rate=100.0, burst=5, global_rate=100.0, max_wait=5.0)
        lim.penalize("slow", 0.6, "HTTP 429")
        other = time.time()
        lim.acquire("fast")
        self.assertLess(time.time() - other, 0.3)
        started = time.time()
        lim.acquire("slow")
        self.assertGreaterEqual(time.time() - started, 0.4)

    def test_snapshot_reports_lanes_and_cooling(self):
        lim = thr.RateLimiter(rate=6.0, burst=6, global_rate=20.0)
        lim.acquire("deepseek")
        lim.penalize("deepseek", 3.0, "HTTP 429")
        snap = lim.snapshot()
        self.assertTrue(snap["enabled"])
        self.assertIn("deepseek", snap["lanes"])
        self.assertIn("deepseek", snap["cooling"])

    def test_limiter_for_is_shared_and_retuned_from_config(self):
        tmp = tempfile.mkdtemp(prefix="thr-")
        config = Config(pathlib.Path(tmp), data={"throttle": {"rate_per_sec": 3, "burst": 2,
                                                             "global_rate_per_sec": 9}})
        first = thr.limiter_for(config)
        second = thr.limiter_for(config)
        self.assertIs(first, second)
        snap = first.snapshot()
        self.assertEqual(snap["rate_per_sec"], 3)
        self.assertEqual(snap["global_rate_per_sec"], 9)

    def test_wait_is_bounded(self):
        lim = thr.RateLimiter(rate=0.5, burst=1, global_rate=1.0, max_wait=0.3)
        started = time.time()
        for _ in range(3):
            lim.acquire("bounded")
        self.assertLess(time.time() - started, 2.0)


class TestRetention(unittest.TestCase):
    """Caps, without ever destroying a file."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="retention-"))
        runs = self.tmp / "journal" / "runs"
        runs.mkdir(parents=True)
        self.runs = runs
        for index in range(12):
            folder = runs / ("202601%02d-090000-job-%02d" % (index + 1, index))
            folder.mkdir()
            (folder / "transcript.jsonl").write_text('{"step": %d}\n' % index * 90,
                                                     encoding="utf-8")
            age = (12 - index) * 86400 * 3          # three days apart, oldest first
            stamp = time.time() - age
            os.utime(folder, (stamp, stamp))
        for index in range(9):
            pending = self.tmp / "outbox" / "pending"
            pending.mkdir(parents=True, exist_ok=True)
            (pending / ("ticket-%02d.json" % index)).write_text("{}", encoding="utf-8")
        self.config = Config(self.tmp)
        ret.write_policy(self.config, keep_runs=5, keep_pending=4, keep_days=30)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def all_files(self):
        return sorted(p.relative_to(self.tmp).as_posix()
                      for p in self.tmp.rglob("*") if p.is_file())

    def test_policy_write_is_visible_immediately(self):
        cfg = ret.settings_of(self.config)
        self.assertEqual(cfg["keep_runs"], 5)
        self.assertEqual(cfg["keep_pending"], 4)

    def test_survey_reports_the_cold_tail(self):
        report = ret.survey(self.config)
        self.assertEqual(report["runs_total"], 12)
        self.assertEqual(report["runs_to_archive"], 7)
        self.assertEqual(report["pending_to_archive"], 5)
        self.assertEqual(report["settings"]["keep_runs"], 5)

    def test_apply_moves_runs_and_keeps_the_newest(self):
        result = ret.apply(self.config, dry_run=False)
        self.assertEqual(result["moved"], 12)          # seven runs, five approvals
        live = sorted(p.name for p in self.runs.iterdir())
        self.assertEqual(len(live), 5)                 # the newest five stay put
        archived = [p for p in (self.tmp / "journal" / "archive").rglob("transcript.jsonl")]
        self.assertEqual(len(archived), 7)

    def test_nothing_is_ever_deleted(self):
        before = self.all_files()
        ret.apply(self.config, dry_run=False)
        after = self.all_files()
        names_before = {p.split("/")[-1] for p in before}
        names_after = {p.split("/")[-1] for p in after}
        self.assertTrue(names_before <= names_after,
                        "missing: %s" % sorted(names_before - names_after))
        self.assertGreaterEqual(len(after), len(before))

    def test_compression_keeps_the_original_by_default(self):
        big = self.runs / "20260112-090000-job-11" / "transcript.jsonl"
        raw = big.read_bytes()
        size = ret._compress(big, drop_original=False)
        self.assertEqual(size, len(raw))
        self.assertTrue(big.exists())
        import gzip
        with gzip.open(str(big) + ".gz", "rb") as handle:
            self.assertEqual(handle.read(), raw)

    def test_today_is_never_yanked(self):
        fresh = self.runs / "today-090000-job-99"
        fresh.mkdir()
        (fresh / "transcript.jsonl").write_text("{}\n", encoding="utf-8")
        ret.apply(self.config, dry_run=False)
        self.assertTrue(fresh.exists())

    def test_dry_run_changes_nothing(self):
        before = self.all_files()
        result = ret.apply(self.config, dry_run=True)
        self.assertEqual(result["moved"], 12)
        self.assertEqual(self.all_files(), before)

    def test_apply_is_idempotent(self):
        ret.apply(self.config, dry_run=False)
        self.assertEqual(ret.apply(self.config, dry_run=False)["moved"], 0)

    def test_archive_keeps_reading(self):
        ret.apply(self.config, dry_run=False)
        archived = list((self.tmp / "journal" / "archive").rglob("transcript.jsonl"))
        self.assertTrue(archived)
        for path in archived:
            self.assertIn("step", path.read_text(encoding="utf-8"))

    def test_default_never_drops_an_original(self):
        self.assertFalse(ret.settings_of(self.config)["drop_original"])


class TestSupervisor(unittest.TestCase):
    """The parts of staying open that can be tested without leaving it open."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="super-"))
        self.config = Config(self.tmp)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_ceiling_allows_a_real_team(self):
        ceiling = sup.host_ceiling()
        self.assertGreaterEqual(ceiling, 26)
        self.assertLessEqual(ceiling, 64)
        self.assertEqual(ceiling, max(4, min(64, (os.cpu_count() or 4) * 8 - 2)))

    def test_memory_and_usage_are_real_numbers(self):
        usage = sup.process_usage()
        self.assertIn("threads", usage)
        self.assertIn("cpu_s", usage)
        self.assertGreaterEqual(usage["threads"], 1)
        if os.name == "nt":
            self.assertIsInstance(usage["rss_mb"], float)
            self.assertGreater(usage["rss_mb"], 1.0)

    def test_heartbeat_round_trip(self):
        boss = sup.ServeSupervisor(self.tmp, port=8799)
        written = boss.write_heartbeat()
        read = sup.ServeSupervisor.read_heartbeat(self.tmp)
        self.assertEqual(read["pid"], written["pid"])
        self.assertEqual(read["port"], 8799)
        self.assertIn("uptime_s", read)

    def test_not_alive_before_start(self):
        boss = sup.ServeSupervisor(self.tmp, port=8798)
        self.assertFalse(boss.server_alive())
        self.assertFalse(boss.status()["alive"] if "alive" in boss.status() else False)

    def test_bind_falls_back_when_the_port_is_taken(self):
        holder = socket.socket()
        holder.bind(("127.0.0.1", 0))
        taken = holder.getsockname()[1]
        holder.listen(1)
        try:
            boss = sup.ServeSupervisor(self.tmp, port=taken)
            httpd = boss._bind(attempts=4)
            try:
                self.assertNotEqual(boss.port, taken)
                self.assertGreater(boss.port, taken)
            finally:
                httpd.server_close()
        finally:
            holder.close()

    def test_housekeeping_applies_retention(self):
        runs = self.config.path("journal", "runs")
        runs.mkdir(parents=True, exist_ok=True)
        for index in range(8):
            folder = runs / ("old-%02d" % index)
            folder.mkdir()
            (folder / "transcript.jsonl").write_text("{}\n", encoding="utf-8")
            stamp = time.time() - 86400 * 40
            os.utime(folder, (stamp, stamp))
        ret.write_policy(self.config, keep_runs=2, keep_days=10)
        boss = sup.ServeSupervisor(self.tmp, port=8797)
        boss._housekeeping()
        self.assertEqual(len(list(runs.iterdir())), 2)
        self.assertTrue(list((self.tmp / "journal" / "archive").iterdir()))

    def test_stop_is_prompt_and_idempotent(self):
        boss = sup.ServeSupervisor(self.tmp, port=8796, heartbeat_s=30, housekeeping_s=30)
        boss.install_signal_handlers()
        started = threading.Thread(target=boss.run)
        started.start()
        deadline = time.time() + 15
        while time.time() < deadline and not boss.server_alive():
            time.sleep(0.1)
        self.assertTrue(boss.server_alive())
        first = time.time()
        boss.stop("test")
        started.join(timeout=10)
        self.assertLess(time.time() - first, 6.0)
        self.assertFalse(started.is_alive())
        boss.stop("test again")            # must not raise

    def test_the_loop_does_not_spin(self):
        """Idle cost is the whole point: it is open all day."""
        boss = sup.ServeSupervisor(self.tmp, port=8795, heartbeat_s=0.4,
                                   housekeeping_s=30)
        before = sup.process_usage()["cpu_s"]
        boss.install_signal_handlers()
        runner = threading.Thread(target=boss.run)
        runner.start()
        time.sleep(2.5)
        middle = sup.process_usage()["cpu_s"]
        boss.stop("idle test")
        runner.join(timeout=10)
        self.assertLess(middle - before, 1.5, "the supervisor is burning CPU while idle")


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestItDoesNotGiveUp(unittest.TestCase):
    """The promises that only show up over a long day."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="stayup-"))
        self.config = Config(self.tmp)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_a_dead_listener_comes_back(self):
        """If the HTTP thread dies, the supervisor starts a new one."""
        boss = sup.ServeSupervisor(self.tmp, port=8813, heartbeat_s=0.3,
                                   housekeeping_s=0)
        real_bind, calls = boss._bind, {"n": 0}

        def dying_bind():
            httpd = real_bind()
            if calls["n"] == 0:                      # the first listener dies
                def boom(*_a, **_k):
                    raise RuntimeError("listener died")
                httpd.serve_forever = boom
            calls["n"] += 1
            return httpd

        boss._bind = dying_bind
        boss.start(announce=False)
        try:
            # the restart has a backoff, so wait for the listener to be back,
            # not merely for the counter to move
            deadline = time.time() + 15
            while time.time() < deadline and not (boss.restarts >= 1 and boss.server_alive()):
                time.sleep(0.2)
            self.assertGreaterEqual(boss.restarts, 1, "the supervisor did not restart")
            self.assertTrue(boss.server_alive(), "the listener did not come back")
        finally:
            boss.stop()

    def test_zero_housekeeping_means_off_not_a_hot_loop(self):
        """0 disables housekeeping; it must not run on every tick."""
        boss = sup.ServeSupervisor(self.tmp, port=8815, heartbeat_s=0.3,
                                   housekeeping_s=0)
        self.assertEqual(boss.housekeeping_s, 0.0)
        seen = {"n": 0}
        boss._housekeeping = lambda: seen.__setitem__("n", seen["n"] + 1)
        boss.start(announce=False)
        try:
            time.sleep(1.2)
            self.assertEqual(seen["n"], 0)
        finally:
            boss.stop()

    def test_a_tiny_housekeeping_interval_is_floored(self):
        boss = sup.ServeSupervisor(self.tmp, port=8817, housekeeping_s=0.01)
        self.assertGreaterEqual(boss.housekeeping_s, 5.0)
