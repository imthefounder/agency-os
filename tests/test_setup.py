"""The welcome wizard: the interview has to reach the person it was written for.

The failure this file exists to prevent: the folder ships `profile/self.md`
already written, so `megha.py init` never runs, and the dashboard never asked her
anything. Keys had a UI; the interview did not.

So these tests run the real routes against a temp copy: the form opens pre-filled,
an edit is kept as her own file next to the shipped one, an unchanged answer writes
nothing at all, an unknown question is refused before it can become a file, and the
marker is what stops the wizard appearing on every load.
"""
from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from tests.support import ROOT, AgencyTestCase
from kernel import onboarding
from kernel.config import Config
from kernel.server import Runner, make_handler


class TestWelcomeWizard(AgencyTestCase):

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

    # --- helpers ----------------------------------------------------
    def get(self, path):
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (self.port, path),
                                    timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def post(self, path, payload):
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path),
                                     data=data,
                                     headers={"content-type": "application/json"},
                                     method="POST")
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def post_expecting_refusal(self, path, payload):
        try:
            self.post(path, payload)
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))
        self.fail("%s accepted a payload it should have refused" % path)

    def profile(self):
        return self.root / "profile"

    # --- the interview ----------------------------------------------
    def test_the_wizard_asks_exactly_what_the_terminal_asks(self):
        """One source of truth, or the two interviews drift apart."""
        _, state = self.get("/api/setup")
        keys = [row["key"] for row in state["questions"]]
        self.assertEqual(keys, [key for key, _q, _d in onboarding.QUESTIONS])
        self.assertIn("hopes", keys, "the wizard asks what she wants off her plate")

    def test_every_question_carries_its_own_words(self):
        _, state = self.get("/api/setup")
        for row in state["questions"]:
            self.assertTrue(row["question"].strip(), row["key"])
            self.assertTrue(row["default"].strip() or row["key"] == "corrections",
                            "%s has no default and no reason to be blank" % row["key"])

    def test_the_form_opens_pre_filled_from_the_folder(self):
        """Her file is what makes it a two-minute review, not a blank form."""
        _, state = self.get("/api/setup")
        by_key = {row["key"]: row for row in state["questions"]}
        self.assertIn("Megan", by_key["self"]["answer"])
        self.assertEqual(by_key["self"]["source"], "self.md")
        self.assertFalse(by_key["self"]["edited"])

    def test_finishing_is_what_stops_it_appearing_again(self):
        _, state = self.get("/api/setup")
        self.assertTrue(state["needs_setup"])
        self.assertFalse(state["completed"])
        _, out = self.post("/api/setup/finish", {"skipped": ["one key"]})
        self.assertTrue(out["ok"])
        _, after = self.get("/api/setup")
        self.assertFalse(after["needs_setup"])
        self.assertTrue(after["completed_at"])
        marker = json.loads((self.profile() / onboarding.SETUP_MARKER).read_text(encoding="utf-8"))
        self.assertEqual(marker["skipped"], ["one key"])
        self.assertEqual(marker["questions"], len(onboarding.QUESTIONS))

    def test_a_broken_marker_is_treated_as_not_finished_rather_than_crashing(self):
        (self.profile() / onboarding.SETUP_MARKER).write_text("{not json", encoding="utf-8")
        _, state = self.get("/api/setup")
        self.assertTrue(state["needs_setup"])
        self.assertEqual(state["completed_at"], "")

    # --- saving her answers -----------------------------------------
    def test_an_edited_answer_becomes_her_file_and_leaves_the_original_untouched(self):
        original = (self.profile() / "self.md").read_bytes()
        facts_before = len((self.profile() / "facts.jsonl").read_text(encoding="utf-8").splitlines())
        _, out = self.post("/api/setup/answer",
                           {"answers": {"self": "Kristen — makes things and writes them down."}})
        self.assertEqual(out["written"], ["self.local.md"])
        self.assertEqual(out["facts_added"], 1)
        self.assertEqual((self.profile() / "self.md").read_bytes(), original,
                         "the file that shipped was overwritten")
        her = (self.profile() / "self.local.md").read_text(encoding="utf-8")
        self.assertIn("Kristen — makes things", her)
        facts_after = len((self.profile() / "facts.jsonl").read_text(encoding="utf-8").splitlines())
        self.assertEqual(facts_after, facts_before + 1)
        # and it now reads back as hers
        _, state = self.get("/api/setup")
        row = [r for r in state["questions"] if r["key"] == "self"][0]
        self.assertTrue(row["edited"])
        self.assertEqual(row["source"], "self.local.md")

    def test_clicking_through_without_changing_anything_writes_nothing(self):
        _, state = self.get("/api/setup")
        answers = {row["key"]: row["answer"] for row in state["questions"]}
        _, out = self.post("/api/setup/answer", {"answers": answers})
        self.assertEqual(out["written"], [])
        self.assertEqual(out["facts_added"], 0)
        self.assertEqual(sorted(p.name for p in self.profile().glob("*.local.md")), [])

    def test_the_same_edit_twice_does_not_repeat_itself(self):
        first = self.post("/api/setup/answer", {"answers": {"voice": "Short sentences."}})[1]
        self.assertEqual(first["written"], ["voice.local.md"])
        second = self.post("/api/setup/answer", {"answers": {"voice": "Short sentences."}})[1]
        self.assertEqual(second["written"], [])
        self.assertEqual(second["facts_added"], 0)

    def test_an_unknown_question_is_refused_before_it_becomes_a_file(self):
        code, body = self.post_expecting_refusal(
            "/api/setup/answer", {"answers": {"../../evil": "x"}})
        self.assertEqual(code, 400)
        self.assertIn("../../evil", body["refused"])
        self.assertFalse((self.root / "evil").exists())
        self.assertFalse((self.root.parent / "evil").exists())
        self.assertEqual(sorted(p.name for p in self.profile().glob("*.local.md")), [])

    def test_a_mixed_payload_writes_nothing_at_all(self):
        payload = {"answers": {"self": "Someone", "not_a_question": "x"}}
        code, _body = self.post_expecting_refusal("/api/setup/answer", payload)
        self.assertEqual(code, 400)
        self.assertFalse((self.profile() / "self.local.md").exists(),
                         "a refused payload still wrote the valid half")

    def test_empty_and_malformed_payloads_are_refused(self):
        for payload in ({}, {"answers": {}}, {"answers": []}, {"answers": "self"}):
            code, _body = self.post_expecting_refusal("/api/setup/answer", payload)
            self.assertEqual(code, 400, payload)

    # --- the key step ------------------------------------------------
    def test_the_key_step_reports_presence_and_never_a_value(self):
        secret = "example-credential-value-not-real-0001"
        (self.root / ".env").write_text("DEEPSEEK_API_KEY=%s\n" % secret, encoding="utf-8")
        raw = urllib.request.urlopen("http://127.0.0.1:%d/api/setup" % self.port,
                                     timeout=20).read().decode("utf-8")
        self.assertNotIn(secret, raw, "a key value reached the setup payload")
        state = json.loads(raw)
        row = [k for k in state["keys"] if k["env"] == "DEEPSEEK_API_KEY"]
        self.assertEqual(len(row), 1)
        self.assertTrue(row[0]["set"])
        self.assertTrue(row[0]["masked"])
        self.assertTrue(state["lanes"], "the lane list is what makes the key step honest")

    def test_the_key_step_tells_the_truth_about_what_is_wired(self):
        """`offline` is what the header reads, so it has to agree with the lanes."""
        _, state = self.get("/api/setup")
        self.assertEqual(state["offline"], not state["lanes"])
        for row in state["keys"]:
            self.assertEqual(row["set"], bool(row["masked"]),
                             "%s claims a key it cannot show or shows one it says it lacks"
                             % row["env"])
        wired = {row["provider"] for row in state["keys"] if row["set"]}
        for name in state["lanes"]:
            self.assertIn(name, wired, "%s is a live lane with no key on the list" % name)

    # --- the page itself --------------------------------------------
    def test_the_dashboard_ships_the_wizard(self):
        page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-page="welcome"', page)
        self.assertIn("/static/welcome.js", page)
        self.assertIn("needs_setup", page, "the first-run hook is what makes it appear")
        wizard = (ROOT / "web" / "welcome.js").read_text(encoding="utf-8")
        # It registers itself on the dashboard's own page table rather than
        # replacing anything, and it uses the routes the kernel actually serves.
        self.assertIn("typeof pages", wizard)
        self.assertIn("pages.welcome = function", wizard)
        self.assertIn("/api/setup/answer", wizard)
        self.assertIn("/api/setup/finish", wizard)
        self.assertIn("/api/settings", wizard)

    def test_every_wizard_step_has_a_way_forward_and_a_way_out(self):
        wizard = (ROOT / "web" / "welcome.js").read_text(encoding="utf-8")
        self.assertIn("Skip the rest for now", wizard)
        self.assertIn("wz-next", wizard)
        self.assertIn("wz-back", wizard)

    def test_the_wizard_does_not_shadow_an_explicit_tab(self):
        page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn("if (!want && setup.needs_setup)", page,
                      "an explicit hash must win over the first-run redirect")


if __name__ == "__main__":
    unittest.main()
