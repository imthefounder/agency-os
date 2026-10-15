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

    def test_insights_carries_the_three_numbers_the_command_tab_draws(self):
        # The Command tab needs all three, and they are not the same number:
        # max_parallel is the *setting* (the width a run starts at), roster is
        # how many agents exist, and ceiling is what this machine will actually
        # carry in one run. Reading the setting as if it were the machine's
        # limit is how the tab came to say "your machine allows up to 36" with a
        # box beside it that accepts 62.
        code, body = self.get("/api/insights")
        self.assertEqual(code, 200)
        ins = json.loads(body)
        for key in ("max_parallel", "roster", "ceiling"):
            self.assertIn(key, ins)
        self.assertGreaterEqual(int(ins["roster"]), ROSTER_FLOOR)
        self.assertGreaterEqual(int(ins["ceiling"]), 1)
        # 64 is the hard cap the orchestrator applies to a swarm; a promise above
        # it would be a promise the run would silently drop.
        self.assertLessEqual(int(ins["ceiling"]), 64)

    def test_the_ceiling_comes_from_the_machine_not_from_the_setting(self):
        # The same function the run path clamps a swarm with, so the number on
        # screen and the number of seats that actually run cannot drift.
        from kernel.supervisor import host_ceiling
        code, body = self.get("/api/insights")
        self.assertEqual(json.loads(body)["ceiling"], host_ceiling())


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

    def test_settings_route_carries_her_consent_decisions(self):
        # What she let it reach, plus whether the web is on. The dashboard shows
        # those decisions; it must never be able to make them.
        code, body = self.get("/api/settings")
        self.assertEqual(code, 200)
        agency = json.loads(body)["agency"]
        self.assertIn("grants", agency)
        self.assertIsInstance(agency["grants"], list)
        self.assertIn("allow_network", agency)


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
        # to draw it. A button without a page is a dead control. A page may live
        # in a companion script (the wizard does), so read every script the page
        # actually ships - and fail if one of those is referenced but missing.
        import re as _re
        buttons = _re.findall(r'<button data-page="([a-z]+)"', self.html)
        self.assertGreaterEqual(len(buttons), 9)
        source = self.dashboard
        for asset in _re.findall(r'<script src="/static/([^"?]+)', self.html):
            path = ROOT / "web" / asset
            self.assertTrue(path.exists(),
                            "%s is in the page and not in the folder" % asset)
            source += path.read_text(encoding="utf-8")
        for page in buttons:
            self.assertIn('pages.%s = function' % page, source)
        self.assertIn('id="view"', self.html)
        for tab in ("command", "live", "agents", "playbooks", "runs", "approvals"):
            self.assertIn('data-page="%s"' % tab, self.html)

    def test_the_shape_buttons_move_the_number(self):
        # "Whole bench" that leaves the box at 36 is a dead control: she clicked
        # it, the number did not move, and the label promised a bench that was
        # never put on the job. Each shape now writes its own width, and the note
        # underneath says which number is which.
        self.assertIn("function widthFor(which)", self.html)
        self.assertIn('$("#width").value = widthFor(mode)', self.html)
        self.assertIn("function explainWidth()", self.html)
        self.assertIn('$("#width").oninput = explainWidth', self.html)
        # one agent is 1, whole bench is min(roster, ceiling) - never the roster
        # on its own, because a swarm is clamped to what the host will carry.
        body = self.html.split("function widthFor(which)")[1].split("function explainWidth")[0]
        self.assertIn('if (which === "single") return 1;', body)
        self.assertIn('if (which === "swarm") return Math.min(roster, ceiling);', body)

    def test_write_files_says_what_it_does(self):
        # A lone checkbox with no context. It now carries a tooltip and a line
        # under it that states the scope (this workplace folder; a grant
        # elsewhere) and that nothing is deleted.
        self.assertIn('id="write-note"', self.html)
        self.assertIn("nothing is ever deleted", self.html)
        self.assertIn('title="Lets the agents save what they produce', self.html)

    def test_the_leverage_tab_states_what_it_can_actually_reach(self):
        # The old copy said it "will not browse the open web on its own, and it
        # will not reach outside its own folder". Both are false: search is wired
        # and access grants exist. Claims on that tab have to match the kernel.
        self.assertIn("What it can reach", self.html)
        self.assertIn("access grant", self.html)
        self.assertIn("access revoke", self.html)
        self.assertIn("it will not grant itself one", self.html)
        self.assertNotIn("It will not browse the open web on its own", self.html)
        # ...and the two commands it names as the way in are real commands.
        sub = self._subcommands()
        for word in ("access", "web"):
            self.assertIn(word, sub)
        for word, action in (("access", "grant"), ("access", "revoke"),
                             ("web", "check"), ("web", "search"), ("web", "browse")):
            self.assertIn(action, self._word_choices(sub[word]),
                          "%s %s is not a thing the CLI can do" % (word, action))

    def test_every_command_the_leverage_tab_prints_is_a_real_command(self):
        # The tab's header says "every one of these runs". That is a claim, so it
        # is tested against the parser itself rather than against a list someone
        # typed once and never re-checked.
        import re as _re
        sub = self._subcommands()
        block = self.html.split("const cheat = [", 1)[1].split("];", 1)[0]
        cmds = _re.findall(r'"python megha\.py ([^"]+)"', block)
        self.assertEqual(len(cmds), 12, "the cheat list changed shape")
        for raw in cmds:
            words = raw.replace('\\"', "").split()
            self.assertIn(words[0], sub, "%s is not a command" % raw)
            # the second word is only an action when it is a bare word - a quoted
            # argument comes next in most of these
            if len(words) > 1 and words[1].isalpha():
                self.assertIn(words[1], self._word_choices(sub[words[0]]),
                              "%s is not an action of %s" % (raw, words[0]))

    def test_the_swarm_line_on_the_help_page_is_runable_as_printed(self):
        # It printed `--mode swarm --team-size 36` while the parser accepted
        # neither: argparse rejected "--mode swarm" outright and --team-size did
        # not exist. A how-to page whose line cannot run is worse than no page.
        import re as _re
        line = _re.search(r'python3 megha\.py run "[^"]*" --mode swarm[^<\n]*', self.html)
        self.assertIsNotNone(line, "the swarm how-to line is gone")
        run_parser = self._subcommands()["run"]
        modes, flags = set(), set()
        for action in run_parser._actions:
            if action.dest == "mode":
                modes = set(getattr(action, "choices", None) or [])
            flags |= set(action.option_strings)
        self.assertIn("swarm", modes, "the CLI must accept the mode the page prints")
        for flag in _re.findall(r"--[a-z-]+", line.group(0)):
            self.assertIn(flag, flags, "%s is not a flag of `run`" % flag)

    def test_the_dashboard_cannot_grant_itself_a_folder(self):
        # The gate is the product. If the page could grant a folder, an agent
        # could ask the page to. Consent stays a terminal-only act.
        self.assertIn('id="set-reach"', self.html)
        self.assertIn("it cannot grant anything, on purpose", self.html)
        self.assertIn("access revoke", self.html)
        for route in ("/api/access", "/api/grant", "/api/reach"):
            self.assertNotIn(route, self.dashboard)

    @staticmethod
    def _subcommands():
        from kernel.cli import build_parser
        for action in build_parser()._actions:
            if action.dest == "command" and getattr(action, "choices", None):
                return action.choices
        return {}

    @staticmethod
    def _word_choices(parser):
        """The words a subcommand accepts, as positionals or choices."""
        chosen = set()
        for action in parser._actions:
            if action.dest == "help":
                continue
            chosen |= set(getattr(action, "choices", None) or [])
        return chosen

    def test_the_help_panel_uses_american_spelling(self):
        # She flagged it: the panel is labelled Customize, in the title and the
        # tab. (The localStorage key keeps its old name on purpose - renaming it
        # would orphan the change log she has already written.)
        self.assertNotIn("Customise", self.dashboard)
        self.assertIn("Help &amp; Customize", self.dashboard)

    def test_the_help_panel_reports_the_address_it_is_served_on(self):
        # A remembered 8765 is wrong on exactly the machine where she has gone
        # looking for help: the supervisor steps up to the next free port when
        # 8765 is taken (which is why hers is on 8766). The panel reads the
        # address off the page it is running in instead of asserting one.
        self.assertIn("function here()", self.dashboard)
        self.assertIn('"The address is <code>" + here() + "</code>', self.dashboard)
        self.assertNotIn("The address is <code>http://127.0.0.1:8765</code>", self.dashboard)
        # and the behaviour it describes is the behaviour the supervisor has
        from kernel.supervisor import ServeSupervisor
        sup = (ROOT / "kernel" / "supervisor.py").read_text(encoding="utf-8")
        self.assertIn("port %d was busy - using %d instead", sup)
        self.assertTrue(ServeSupervisor)
