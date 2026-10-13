"""The dashboard: routes must answer, and long runs must not block the UI."""
from __future__ import annotations

import json
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from tests.support import ROOT, EXPECTED_ROSTER, AgencyTestCase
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
        self.assertEqual(json.loads(body)["roster"], EXPECTED_ROSTER)

    def test_agents_route(self):
        code, body = self.get("/api/agents")
        self.assertEqual(code, 200)
        self.assertEqual(len(json.loads(body)), EXPECTED_ROSTER)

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
        self.assertIn("Agency OS", body)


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

    def test_no_external_scripts_or_cdn(self):
        self.assertNotIn("cdn.", self.html)
        self.assertNotIn("http://", self.html.replace("http://127.0.0.1", ""))
        self.assertNotIn("https://", self.html)

    def test_errors_are_surfaced_not_swallowed(self):
        self.assertIn('window.addEventListener("error"', self.html)
        self.assertIn('window.addEventListener("unhandledrejection"', self.html)

    def test_mode_read_is_defensive(self):
        self.assertIn('document.querySelector("#mode-seg label.on")||document.querySelector("#mode-seg label")',
                      self.html)

    def test_at_agent_in_the_text_wins_over_the_dropdown(self):
        self.assertIn("goal.match(/^@([a-z0-9_\\-]+)\\s*/i)", self.html)
        self.assertIn("task:text", self.html)

    def test_meta_line_reads_the_journal_shape(self):
        self.assertIn("r.meta&&r.meta.stats", self.html)
        self.assertIn('r.meta&&r.meta.review', self.html)

    def test_every_tab_id_exists(self):
        for tab in ("run", "agents", "queue", "memory", "jobs", "runs"):
            self.assertIn('id="tab-%s"' % tab, self.html)
            self.assertIn('data-tab="%s"' % tab, self.html)
