"""The dashboard: routes must answer, and long runs must not block the UI."""
from __future__ import annotations

import json
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from tests.support import ROOT, ROSTER_FLOOR, AgencyTestCase
from kernel.config import Config
from kernel.server import Runner, make_handler


class TestDashboard(AgencyTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

    def setUp(self):
        super().setUp()
        # one server for the whole test class is ideal, but the temp root differs
        # per test, so start one per test on an ephemeral port.
        web = self.root / "web"
        if not web.exists():
            web = self.root
        self.runner = Runner(Config(self.root))
        handler = make_handler(Config(self.root), self.runner, web)
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self._stop)

    def _stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    # --- helpers ----------------------------------------------------
    def get(self, path):
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (self.port, path),
                                   timeout=20) as resp:
            return resp.status, resp.read().decode("utf-8")

    def post(self, path, payload):
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path),
                                     data=data,
                                     headers={"content-type": "application/json"},
                                     method="POST")
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    # --- tests ------------------------------------------------------
    def test_status_route(self):
        code, body = self.get("/api/status")
        self.assertEqual(code, 200)
        self.assertGreaterEqual(json.loads(body)["roster"], ROSTER_FLOOR)

    def test_agents_route(self):
        code, body = self.get("/api/agents")
        self.assertEqual(code, 200)
        listed = len(json.loads(body))
        self.assertGreaterEqual(listed, ROSTER_FLOOR)
        # the two routes must agree: a roster that is counted one way here and
        # another way there is how a dashboard ends up disagreeing with the CLI
        _, status = self.get("/api/status")
        self.assertEqual(listed, json.loads(status)["roster"])

    def test_skills_tools_memory_jobs_inbox_routes(self):
        for route, key in (("/api/skills", None), ("/api/tools", None),
                           ("/api/jobs", "jobs"), ("/api/inbox", "tasks")):
            with self.subTest(route=route):
                code, body = self.get(route)
                self.assertEqual(code, 200)
                payload = json.loads(body)
                if key:
                    self.assertIn(key, payload)
        code, body = self.get("/api/memory?q=creator")
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body))

    def test_unknown_route_is_404_json(self):
        try:
            self.get("/api/nope")
            self.fail("expected 404")
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, 404)

    def test_ask_returns_a_job_and_completes(self):
        code, payload = self.post("/api/ask", {"task": "Draft a short note."})
        self.assertEqual(code, 200)
        job_id = payload["job"]
        for _ in range(60):
            code, body = self.get("/api/run_status?id=%s" % job_id)
            data = json.loads(body)
            if data.get("status") in ("done", "failed"):
                break
            time.sleep(0.25)
        self.assertEqual(data.get("status"), "done", data)
        self.assertTrue(data["result"]["deliverable"])

    def test_ask_requires_a_task(self):
        try:
            self.post("/api/ask", {})
            self.fail("expected 400")
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, 400)

    def test_task_route_adds_to_the_inbox(self):
        code, payload = self.post("/api/task", {"task": "Review the memo"})
        self.assertEqual(code, 200)
        self.assertEqual(payload["status"], "open")

    def test_index_page_renders(self):
        code, body = self.get("/")
        self.assertEqual(code, 200)
        self.assertIn("MegHA OS", body)


if __name__ == "__main__":
    unittest.main()


class TestDashboardDataRoutes(AgencyTestCase):
    """Every panel in the dashboard is backed by a route that must work."""

    def setUp(self):
        super().setUp()
        web = self.root / "web"
        if not web.exists():
            web = self.root
        self.runner = Runner(Config(self.root))
        handler = make_handler(Config(self.root), self.runner, web)
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self._stop)

    def _stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def get(self, path):
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (self.port, path),
                                   timeout=20) as resp:
            return resp.status, resp.read().decode("utf-8")

    def post(self, path, payload):
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path),
                                     data=data,
                                     headers={"content-type": "application/json"},
                                     method="POST")
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def test_queue_round_trip_through_the_api(self):
        code, added = self.post("/api/task", {"task": "check the tracker", "priority": 1})
        self.assertEqual(code, 200)
        self.assertEqual(added["status"], "open")
        code, listing = self.post("/api/task_done", {"id": added["id"]})
        self.assertEqual(listing["status"], "done")

    def test_completing_an_unknown_task_is_404(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post("/api/task_done", {"id": "no-such-task"})
        self.assertEqual(ctx.exception.code, 404)

    def test_memory_can_be_taught_and_searched_from_the_api(self):
        code, _ = self.post("/api/memory", {"fact": "prefers Monday briefs by 7am",
                                            "source": "dashboard"})
        self.assertEqual(code, 200)
        code, body = self.get("/api/memory?q=Monday")
        self.assertEqual(code, 200)
        self.assertTrue(any("Monday" in json.dumps(row) for row in json.loads(body)))

    def test_memory_post_requires_a_fact(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post("/api/memory", {"fact": "  "})
        self.assertEqual(ctx.exception.code, 400)

    def test_jobs_route_reports_templates_and_due(self):
        code, body = self.get("/api/jobs")
        self.assertEqual(code, 200)
        payload = json.loads(body)
        self.assertIn("jobs", payload)
        self.assertIn("due", payload)
        self.assertTrue(payload["templates"])

    def test_a_job_can_be_created_from_the_dashboard(self):
        code, body = self.post("/api/job", {"name": "monday-brief",
                                            "goal": "Prepare Monday priorities",
                                            "every_hours": 168})
        self.assertEqual(code, 200)
        self.assertEqual(body.get("name"), "monday-brief")
        code, listing = self.get("/api/jobs")
        self.assertTrue(any(j.get("name") == "monday-brief"
                            for j in json.loads(listing)["jobs"]))

    def test_job_from_template(self):
        code, body = self.post("/api/job_template", {"template": "morning-brief"})
        self.assertEqual(code, 200)
        self.assertTrue(body.get("name"))

    def test_tools_route_describes_the_sandbox(self):
        code, body = self.get("/api/tools")
        names = {row["name"] for row in json.loads(body)}
        self.assertIn("fs.read", names)
        self.assertIn("fs.write", names)

    def test_unknown_route_is_404(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get("/api/nonsense")
        self.assertEqual(ctx.exception.code, 404)


class TestDashboardWiring(unittest.TestCase):
    """No JS runtime here, so guard the wiring itself: each of these strings is a
    contract the browser depends on. A silent failure in the dashboard once hid a
    dead Run button; these assertions are the tripwire."""

    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        # The dashboard is served as index.html plus a second script that adds
        # the vault page and the strategic layer. Wiring is checked against
        # everything the browser actually loads, not just the first file: a rail
        # button whose renderer lives in the other script is still wired.
        extras_js = ROOT / "web" / "dashboard-extras.js"
        cls.dashboard = cls.html + (
            extras_js.read_text(encoding="utf-8") if extras_js.exists() else "")

    def test_no_external_scripts_or_cdn(self):
        for blob in (self.html, self.dashboard):
            self.assertNotIn("cdn.", blob)
            self.assertNotIn("http://", blob.replace("http://127.0.0.1", ""))
            self.assertNotIn("https://", blob)

    def test_errors_are_surfaced_not_swallowed(self):
        self.assertIn('window.addEventListener("error"', self.html)
        self.assertIn('window.addEventListener("unhandledrejection"', self.html)

    def test_mode_read_is_defensive(self):
        # Read the control back from the DOM; if the markup changes shape it
        # must still return something runnable rather than undefined.
        self.assertIn('document.querySelector("#mode-seg .on")||document.querySelector("#mode-seg")',
                      self.html)
        self.assertIn("function currentMode()", self.html)
        self.assertIn("currentMode()", self.html.split("function currentMode()")[1])

    def test_at_agent_in_the_text_wins_over_the_dropdown(self):
        # The rule lives on the server now, so the dashboard, the CLI and
        # Telegram all resolve a typed @name the same way.
        import pathlib as _pathlib
        from kernel.agents import Roster
        from kernel.config import Config
        from kernel.server import parse_at_agent
        root = _pathlib.Path(__file__).resolve().parents[1]
        roster = Roster(Config(root).agents_dir)

        agent, brief = parse_at_agent("@chief-of-staff prep the Monday note",
                                      "writer-editor", roster)
        self.assertEqual(agent, "chief-of-staff")
        self.assertEqual(brief, "prep the Monday note")
        # no name typed: the dropdown stands
        self.assertEqual(parse_at_agent("prep the note", "writer-editor", roster)[0],
                         "writer-editor")
        # an @ that is nobody on the roster stays in the brief, untouched
        agent, brief = parse_at_agent("@nowhere prep the note", "writer-editor", roster)
        self.assertEqual(agent, "writer-editor")
        self.assertIn("@nowhere", brief)
        # and the dashboard tells her the syntax exists
        self.assertIn("@agent-name", self.html)

    def test_meta_line_reads_the_journal_shape(self):
        # A run row can come from the live job runner or from the journal, and
        # either can be missing fields. Both paths are read defensively.
        self.assertIn("r.stats || job.stats", self.html)
        self.assertIn("const stats = run.stats || {}", self.html)
        self.assertIn("run.review ?", self.html)

    def test_every_tab_id_exists(self):
        # Every button in the rail must have somewhere to land, and a renderer
        # to draw it. A button without a page is a dead control.
        import re as _re
        buttons = _re.findall(r'<button data-page="([a-z]+)"', self.html)
        self.assertGreaterEqual(len(buttons), 9)
        for page in buttons:
            self.assertIn('pages.%s = function' % page, self.dashboard)
        self.assertIn('id="view"', self.html)
        for tab in ("command", "live", "agents", "playbooks", "runs", "approvals"):
            self.assertIn('data-page="%s"' % tab, self.html)
