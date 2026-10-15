"""The command line: every documented command must actually answer."""
from __future__ import annotations

import io
import json
import contextlib
import pathlib
import subprocess
import sys
import pathlib
import unittest

from tests.support import ROOT, ROSTER_FLOOR, AgencyTestCase, make_root
from kernel import cli


def run_cli(*args, root):
    """Call the CLI in-process and capture stdout, returns (code, text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = cli.main(["--root", str(root)] + list(args))
    return code, buf.getvalue()


class TestCommands(AgencyTestCase):
    def test_welcome_screen(self):
        code, text = run_cli(root=self.root)
        self.assertEqual(code, 0)
        self.assertIn("MegHA OS", text)
        self.assertIn("Start here", text)

    def test_agents_lists_the_roster(self):
        code, text = run_cli("agents", root=self.root)
        self.assertEqual(code, 0)
        self.assertIn("chief-of-staff", text)
        self.assertIn("fund", text.lower())

    def test_agents_json(self):
        code, text = run_cli("agents", "--json", root=self.root)
        self.assertEqual(code, 0)
        rows = json.loads(text)
        self.assertGreaterEqual(len(rows), ROSTER_FLOOR)
        self.assertIn("topics", rows[0])

    def test_skills(self):
        code, text = run_cli("skills", "--json", root=self.root)
        self.assertEqual(code, 0)
        self.assertGreaterEqual(len(json.loads(text)), 12)

    def test_ask_offline(self):
        code, text = run_cli("ask", "Draft a note.", root=self.root, *[])
        text = text if isinstance(text, str) else ""
        buf_code, out = run_cli("ask", "Draft a note to a founder", "--json",
                                root=self.root)
        self.assertEqual(buf_code, 0)
        payload = json.loads(out)
        self.assertTrue(payload["agent"])
        self.assertIn("OFFLINE", payload["text"])

    def test_run_single(self):
        code, text = run_cli("run", "Draft a memo.", "--mode", "single",
                             "--quiet", "--json", root=self.root)
        self.assertEqual(code, 0)
        payload = json.loads(text)
        self.assertEqual(payload["status"], "ok")
        self.assertTrue(payload["deliverable"])

    def test_team_alias(self):
        code, text = run_cli("team", "Prep Monday.", "--quiet", "--json",
                             root=self.root)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(text)["status"], "ok")

    def test_memory_stats_and_search(self):
        code, text = run_cli("memory", "stats", root=self.root)
        self.assertEqual(code, 0)
        self.assertIn("facts", text.lower())
        code, text = run_cli("memory", "search", "creator stack", root=self.root)
        self.assertEqual(code, 0)
        self.assertIn("creator", text.lower())

    def test_memory_remember_and_facts(self):
        code, _ = run_cli("memory", "remember", "She wants one-page briefs.",
                          "--source", "test", root=self.root)
        self.assertEqual(code, 0)
        code, text = run_cli("facts", "--json", root=self.root)
        self.assertIn("one-page briefs", text)

    def test_memory_correct(self):
        code, text = run_cli("memory", "correct", "The date was 2018, not 2019.",
                             "--about", "launch year", root=self.root)
        self.assertEqual(code, 0)
        self.assertIn("correction", text.lower())

    def test_task_queue(self):
        code, _ = run_cli("task", "add", "Draft the LP update", "--priority", "1",
                          root=self.root)
        self.assertEqual(code, 0)
        code, text = run_cli("task", "list", "--json", root=self.root)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(text)[0]["task"], "Draft the LP update")

    def test_jobs_list_add_and_run(self):
        code, _ = run_cli("jobs", "add", "daily-note", "--goal", "Write the note",
                          "--every", "24", root=self.root)
        self.assertEqual(code, 0)
        code, text = run_cli("jobs", "list", "--json", root=self.root)
        self.assertIn("daily-note", text)
        code, text = run_cli("jobs", "due", "--quiet", root=self.root)
        self.assertEqual(code, 0)

    def test_runs_and_show(self):
        code, text = run_cli("run", "Draft a note.", "--quiet", "--json",
                             root=self.root)
        run_id = json.loads(text)["run_id"]
        code, text = run_cli("runs", "--json", root=self.root)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(text)[0]["id"], run_id)
        code, text = run_cli("runs", run_id, root=self.root)
        self.assertEqual(code, 0)
        self.assertIn("goal:", text)

    def test_config(self):
        code, text = run_cli("config", "--json", root=self.root)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(text)["provider"], "offline")

    def test_hire_then_agents(self):
        code, _ = run_cli("hire", "test-writer", "--role", "writes tests",
                          "--topics", "testing, coverage", root=self.root)
        self.assertEqual(code, 0)
        code, text = run_cli("agents", "--json", root=self.root)
        self.assertIn("test-writer", text)

    def test_init_non_interactive(self):
        code, text = run_cli("init", "--yes", root=self.root)
        self.assertEqual(code, 0)
        self.assertTrue((self.root / "profile" / "self.local.md").exists())

    def test_doctor_json(self):
        code, text = run_cli("doctor", "--json", root=self.root)
        payload = json.loads(text)
        self.assertIn("checks", payload)
        names = {c["check"] for c in payload["checks"]}
        self.assertIn("roster loads", names)
        self.assertIn("tool sandbox blocks escapes", names)

    def test_bad_command_exits_non_zero(self):
        code, _ = run_cli("not-a-command", root=self.root)
        self.assertNotEqual(code, 0)


class TestEntryPoint(AgencyTestCase):
    def test_agency_py_runs_from_a_shell(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "agency.py"), "--root", str(self.root),
             "agents", "--json"],
            capture_output=True, text=True, timeout=120,
            env={"PATH": "/usr/bin:/bin", "AGENCY_OFFLINE": "1", "NO_COLOR": "1",
                 "SYSTEMROOT": "C:\\Windows"})
        self.assertEqual(proc.returncode, 0, proc.stderr[-800:])
        self.assertGreaterEqual(len(json.loads(proc.stdout)), ROSTER_FLOOR)

    def test_python_dash_m_kernel_works(self):
        proc = subprocess.run(
            [sys.executable, "-m", "kernel", "--root", str(self.root), "config",
             "--json"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=120,
            env={"PATH": "/usr/bin:/bin", "AGENCY_OFFLINE": "1", "NO_COLOR": "1",
                 "SYSTEMROOT": "C:\\Windows"})
        self.assertEqual(proc.returncode, 0, proc.stderr[-800:])
        self.assertEqual(json.loads(proc.stdout)["provider"], "offline")

    def test_version_flag(self):
        proc = subprocess.run([sys.executable, str(ROOT / "agency.py"), "--version"],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("MegHA OS", proc.stdout)


if __name__ == "__main__":
    unittest.main()


class TestStatsCommand(AgencyTestCase):
    def test_stats_json_has_the_numbers(self):
        from kernel.cli import main
        import io as _io
        import contextlib
        buf = _io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(["--root", str(self.root), "stats", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buf.getvalue())
        self.assertIn("tokens_total", payload)
        self.assertIn("busiest_agents", payload)
        self.assertGreaterEqual(payload["roster"], ROSTER_FLOOR)

    def test_stats_after_a_run_counts_the_agent(self):
        self.agency.run("Draft a note to a founder.", mode="single")
        stats = self.agency.journal.stats()
        self.assertGreaterEqual(stats["runs"], 1)
        busiest = {}
        for run in self.agency.journal.list_runs(limit=100):
            for name in (run.get("stats") or {}).get("agents_used", []) or []:
                busiest[name] = busiest.get(name, 0) + 1
        self.assertTrue(busiest)


class TestDoctorCoverage(AgencyTestCase):
    def test_doctor_json_reports_every_check_and_the_audit_trail(self):
        from kernel.cli import main
        import io as _io
        import contextlib
        (self.root / "kernel").mkdir(exist_ok=True)
        (self.root / "README.md").write_text("# temp\n", encoding="utf-8")
        buf = _io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(["--root", str(self.root), "doctor", "--json"])
        payload = json.loads(buf.getvalue())
        rows = {row["check"]: row for row in payload["checks"]}
        self.assertIn("audit trail protected", rows)
        self.assertTrue(rows["audit trail protected"]["ok"])
        self.assertTrue(rows["tool sandbox blocks escapes"]["ok"])
        self.assertTrue(rows["tool sandbox write/read"]["ok"])
        # A temp workspace has no test suite and no model key, so doctor must
        # report exactly those two failures and nothing else.
        failed = sorted(name for name, row in rows.items() if not row["ok"])
        self.assertEqual(failed, ["model provider", "tests present"])
        self.assertEqual(code, 1)

    def test_doctor_fails_when_the_roster_is_broken(self):
        from kernel.cli import main
        import io as _io
        import contextlib
        (self.root / "agents" / "broken.md").write_text(
            "---\nname: wrong-name\n---\nno guardrails here\n", encoding="utf-8")
        buf = _io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(["--root", str(self.root), "doctor", "--json"])
        self.assertEqual(code, 1)


class TestOnboardingWritesAWholeProfile(unittest.TestCase):
    """The README promises init writes profile, goals, voice and rules. Prove it."""

    def test_every_answer_lands_in_its_own_file(self):
        from tests.support import make_root
        import shutil
        root = make_root()
        self.addCleanup(lambda: shutil.rmtree(root, ignore_errors=True))
        shutil.rmtree(root / "profile")
        (root / "profile").mkdir()
        from kernel.onboarding import run_init
        result = run_init(root, interactive=False)
        names = sorted(pathlib.Path(p).name for p in result["profile_files"])
        for expected in ("self.md", "world.md", "voice.md", "goals.md",
                         "network.md", "rules.md", "facts.jsonl"):
            self.assertIn(expected, names, names)
        self.assertNotIn("corrections.md", names, "empty answers are skipped")
        # Derived, not a magic number: adding a question should not fail this test,
        # dropping an answer should.
        from kernel.onboarding import QUESTIONS
        answered = sum(1 for _key, _question, default in QUESTIONS if default.strip())
        self.assertEqual(result["facts_added"], answered,
                         "every question that carries an answer becomes one fact")

    def test_existing_profile_is_never_overwritten(self):
        from tests.support import make_root
        import shutil
        root = make_root()          # ships with profile/self.md already present
        self.addCleanup(lambda: shutil.rmtree(root, ignore_errors=True))
        before = (root / "profile" / "self.md").read_text(encoding="utf-8")
        from kernel.onboarding import run_init
        run_init(root, interactive=False)
        self.assertEqual(before, (root / "profile" / "self.md").read_text(encoding="utf-8"))
        self.assertTrue((root / "profile" / "self.local.md").exists())

    def test_onboarded_facts_are_searchable(self):
        from tests.support import make_root
        import shutil
        root = make_root()
        self.addCleanup(lambda: shutil.rmtree(root, ignore_errors=True))
        shutil.rmtree(root / "profile")
        (root / "profile").mkdir()
        from kernel.onboarding import run_init
        from kernel.memory import Memory
        run_init(root, interactive=False)
        hits = Memory(root).search("Cultural Leadership Fund")
        self.assertTrue(hits)
