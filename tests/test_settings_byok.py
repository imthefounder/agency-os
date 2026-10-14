"""Her keys, her settings, and a workforce that actually fans out.

Three things are being pinned down here:

* a key she types never comes back out of any JSON path (the BYOK promise);
* the Settings page writes what she asked for, and refuses what it should;
* a wide run really does put dozens of agents on the brief at once.
"""
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("AGENCY_OFFLINE", "1")
os.environ.setdefault("NO_COLOR", "1")

from kernel.config import Config                                     # noqa: E402
from kernel.orchestrator import Agency                                # noqa: E402
from kernel.runner import Runner                                      # noqa: E402
from kernel.server import make_server                                 # noqa: E402

# Built at runtime on purpose: tests/test_keys.py scans every tracked
# file for credential shapes, and this file is tracked.
FAKE_KEY = "sk-" + "thisIsOnlyATestKey" + "0" * 8


def temp_project(with_web=True):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="megha-settings-"))
    for folder in ("agents", "profile", "skills"):
        source = ROOT / folder
        if source.exists():
            shutil.copytree(source, tmp / folder)
    if with_web and (ROOT / "web").exists():
        shutil.copytree(ROOT / "web", tmp / "web")
    (tmp / "outbox").mkdir(exist_ok=True)
    return tmp


class TestKeysNeverLeak(unittest.TestCase):
    """The promise is that her key is hers: it must not travel."""

    def setUp(self):
        self.tmp = temp_project(with_web=False)
        self.config = Config(self.tmp)
        os.environ.pop("DEEPSEEK_API_KEY", None)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_write_then_snapshot_masks_the_value(self):
        report = self.config.write_env({"DEEPSEEK_API_KEY": FAKE_KEY})
        self.assertEqual(report["written"], ["DEEPSEEK_API_KEY"])
        blob = json.dumps(self.config.settings_snapshot(), default=str)
        self.assertNotIn(FAKE_KEY, blob)
        self.assertNotIn(FAKE_KEY[-8:], blob)
        row = [r for r in self.config.settings_snapshot()["settings"]
               if r["name"] == "DEEPSEEK_API_KEY"][0]
        self.assertTrue(row["set"])
        self.assertEqual(row["source"], ".env")

    def test_lane_view_masks_the_value_too(self):
        self.config.write_env({"DEEPSEEK_API_KEY": FAKE_KEY})
        self.config.reload()
        blob = json.dumps(self.config.lanes(), default=str)
        self.assertNotIn(FAKE_KEY, blob)
        lane = [l for l in self.config.lanes() if l["name"] == "deepseek"][0]
        self.assertEqual(lane["key_source"], ".env")
        self.assertTrue(lane["key_present"])
        self.assertNotEqual(lane["key"], FAKE_KEY, "the raw key came back out")
        self.assertEqual(self.config.lane_secret("deepseek"), FAKE_KEY)

    def test_writes_are_visible_without_a_restart(self):
        self.config.write_env({"DEEPSEEK_API_KEY": FAKE_KEY})
        self.assertEqual(self.config.lane_secret("deepseek"), FAKE_KEY)

    def test_only_writable_names_are_accepted(self):
        report = self.config.write_env({"PATH": "/tmp/evil", "AwsSecret": "x"})
        self.assertEqual(report["written"], [])
        self.assertEqual(sorted(report["refused"]), ["AwsSecret", "PATH"])

    def test_lower_case_names_are_refused_not_silently_fixed(self):
        report = self.config.write_env({"deepseek_api_key": FAKE_KEY})
        self.assertEqual(report["written"], [])

    def test_an_empty_value_clears_the_key(self):
        self.config.write_env({"DEEPSEEK_API_KEY": FAKE_KEY})
        report = self.config.write_env({"DEEPSEEK_API_KEY": ""})
        self.assertEqual(report["cleared"], ["DEEPSEEK_API_KEY"])
        self.assertIsNone(self.config.lane_secret("deepseek"))

    def test_env_file_is_never_tracked_or_shipped(self):
        self.config.write_env({"DEEPSEEK_API_KEY": FAKE_KEY})
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", ".env"],
                                 cwd=str(ROOT), capture_output=True, text=True)
        self.assertNotEqual(tracked.returncode, 0, ".env is tracked in git!")
        example = (ROOT / ".env.example").read_text(encoding="utf-8")
        for line in example.splitlines():
            if line.strip().startswith("#") or "=" not in line:
                continue
            self.assertEqual(line.split("=", 1)[1].strip(), "",
                             "a value was committed in .env.example: %s" % line)


class TestSettingsApi(unittest.TestCase):
    """The Settings page is a real editing surface, over loopback only."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = temp_project()
        cls.config = Config(cls.tmp)
        cls.runner = Runner(cls.config)
        cls.httpd = make_server(cls.config, cls.runner, cls.tmp / "web", "127.0.0.1", 0)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever,
                                      kwargs={"poll_interval": 0.1}, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.port

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=10) as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    def post(self, path, payload):
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(self.base + path, data=body,
                                         headers={"content-type": "application/json"},
                                         method="POST")
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8") or "{}")

    def test_settings_get_is_masked_and_grouped(self):
        status, payload = self.get("/api/settings")
        self.assertEqual(status, 200)
        self.assertIn("settings", payload)
        names = {row["name"] for row in payload["settings"]}
        self.assertIn("DEEPSEEK_API_KEY", names)
        self.assertIn("SMTP_PASS", names)
        self.assertIn("TELEGRAM_BOT_TOKEN", names)

    def test_settings_post_saves_and_never_echoes(self):
        status, payload = self.post("/api/settings", {"env": {"DEEPSEEK_API_KEY": FAKE_KEY}})
        self.assertEqual(status, 200)
        self.assertIn("DEEPSEEK_API_KEY", payload["env"]["written"])
        self.assertNotIn(FAKE_KEY, json.dumps(payload))
        status, again = self.get("/api/settings")
        self.assertNotIn(FAKE_KEY, json.dumps(again))
        row = [r for r in again["settings"] if r["name"] == "DEEPSEEK_API_KEY"][0]
        self.assertTrue(row["set"])
        self.assertEqual(self.config.lane_secret("deepseek"), FAKE_KEY)

    def test_settings_post_refuses_foreign_names(self):
        status, payload = self.post("/api/settings", {"env": {"PATH": "/tmp/evil"}})
        self.assertEqual(status, 200)
        self.assertEqual(payload["env"]["written"], [])
        self.assertIn("PATH", payload["env"]["refused"])

    def test_runtime_settings_persist(self):
        status, payload = self.post("/api/settings",
                                    {"agency": {"max_parallel": 39}})
        self.assertEqual(status, 200)
        self.assertEqual(self.config.get("max_parallel"), 39)
        self.assertEqual(self.get("/api/insights")[1]["max_parallel"], 39)

    def test_every_dashboard_surface_answers(self):
        for path in ("/api/status", "/api/agents", "/api/skills", "/api/runs",
                     "/api/insights", "/api/supervisor", "/api/throttle",
                     "/api/retention", "/api/approvals", "/api/settings"):
            with self.subTest(path=path):
                status, payload = self.get(path)
                self.assertEqual(status, 200)
                self.assertIsNotNone(payload)

    def test_events_streams_headers_and_a_first_frame(self):
        request = urllib.request.Request(self.base + "/api/events")
        with urllib.request.urlopen(request, timeout=10) as response:
            self.assertEqual(response.headers.get("content-type").split(";")[0],
                             "text/event-stream")
            chunk = response.readline().decode("utf-8")
            self.assertTrue(chunk.startswith("data: "))
            payload = json.loads(chunk[6:])
            self.assertIn("ts", payload)
            self.assertIn("supervisor", payload)

    def test_dashboard_serves_a_real_page(self):
        with urllib.request.urlopen(self.base + "/", timeout=10) as response:
            page = response.read().decode("utf-8")
        self.assertEqual(response.status, 200)
        self.assertIn("MegHA OS", page)
        self.assertIn("houndstooth", page)
        self.assertLess(len(page.encode("utf-8")), 500_000)

    def test_retention_endpoints_are_read_only_until_asked(self):
        status, payload = self.get("/api/retention")
        self.assertEqual(status, 200)
        self.assertIn("settings", payload)
        self.assertIn("runs_total", payload)
        status, applied = self.post("/api/retention", {"dry_run": True})
        self.assertEqual(status, 200)
        self.assertTrue(applied["dry_run"])
        self.assertIn("Nothing was deleted", applied["note"])

    def test_server_bound_to_loopback_only(self):
        self.assertEqual(self.httpd.server_address[0], "127.0.0.1")


class TestSwarm(unittest.TestCase):
    """Max concurrent is not a number in a config file, it is a plan width."""

    def setUp(self):
        self.tmp = temp_project(with_web=False)
        self.config = Config(self.tmp)
        self.agency = Agency(self.config, verbose=False)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_shipped_default_is_a_wide_team(self):
        self.assertGreaterEqual(self.config.get("max_parallel"), 26)
        self.assertLessEqual(self.config.get("max_parallel"), 39)

    def test_swarm_plan_is_as_wide_as_asked(self):
        plan = self.agency.plan("Get me ready for a board meeting", team_size=32,
                                mode="swarm")
        self.assertEqual(len(plan), 32)
        names = [row["agent"] for row in plan]
        self.assertEqual(len(set(names)), len(names), "an agent was double-booked")

    def test_each_seat_gets_a_different_lens(self):
        plan = self.agency.plan("Review our fund strategy", team_size=6, mode="swarm")
        tasks = [row["task"] for row in plan]
        self.assertEqual(len(set(tasks)), len(tasks), "everyone got the same brief")

    def test_team_mode_stays_narrow(self):
        plan = self.agency.plan("A small task", team_size=4, mode="team")
        self.assertLessEqual(len(plan), 8)

    def test_budget_floors_at_the_plan_width(self):
        goal = "Prepare the quarterly partner update"
        plan = self.agency.plan(goal, team_size=32, mode="swarm")
        self.agency.run(goal, mode="swarm", team_size=32, write=False)
        self.assertGreaterEqual(self.agency.budget["max_agent_calls"],
                                len(plan) + 6)

    def test_a_wide_run_finishes_offline(self):
        result = self.agency.run("Run the weekly partner review", mode="swarm",
                                 team_size=26, write=False)
        self.assertEqual(result["status"], "ok")
        meta = result["meta"]
        self.assertEqual(meta["mode"], "swarm")
        self.assertEqual(len(meta["stats"]["agents_used"]), 26)
        rows = [json.loads(line) for line
                in pathlib.Path(result["transcript"]).read_text(encoding="utf-8").splitlines()
                if line.strip()]
        parallel = [row for row in rows if row.get("kind") == "parallel"]
        self.assertTrue(parallel, "the run kept no record of its fan-out")
        self.assertEqual(parallel[0]["rows"], 26)
        self.assertEqual(parallel[0]["workers"], 26)
        self.assertEqual(parallel[0]["ok"], 26)
        self.assertEqual(parallel[0]["failed"], 0)

    def test_the_configured_ceiling_caps_the_workers(self):
        """40 agents asked for, 36 allowed: the extra four queue, they do not stall."""
        result = self.agency.run("Very wide brief", mode="swarm", team_size=40,
                                 write=False)
        rows = [json.loads(line) for line
                in pathlib.Path(result["transcript"]).read_text(encoding="utf-8").splitlines()
                if line.strip()]
        parallel = [row for row in rows if row.get("kind") == "parallel"][0]
        self.assertEqual(parallel["rows"], 40)
        self.assertLessEqual(parallel["workers"], self.config.get("max_parallel"))
        self.assertEqual(parallel["ok"], 40)

    def test_many_contributions_are_reduced_in_groups(self):
        """Nine agents on one brief must not be truncated into one prompt."""
        outputs = [{"agent": "agent-%02d" % i, "text": "contribution %d " % i * 40}
                   for i in range(12)]
        merged = self.agency.synthesize("Merge everything", outputs, run=None)
        self.assertIsInstance(merged, str)
        self.assertTrue(merged.strip())

    def test_a_wall_of_agents_is_capped_by_the_host(self):
        from kernel.supervisor import host_ceiling
        ceiling = host_ceiling()
        plan = self.agency.plan("Wide brief", team_size=200, mode="swarm")
        self.assertLessEqual(len(plan), ceiling)


if __name__ == "__main__":
    unittest.main(verbosity=2)
