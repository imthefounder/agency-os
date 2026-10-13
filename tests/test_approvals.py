"""The outbound gate: nothing leaves the machine without an approved ticket."""
import json
import os
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("AGENCY_OFFLINE", "1")

from kernel.approvals import Approvals, digest          # noqa: E402
from kernel.agents import Roster                        # noqa: E402
from kernel.config import Config                        # noqa: E402
from kernel.memory import Memory                        # noqa: E402
from kernel.tools import ToolBox                        # noqa: E402


class ApprovalsTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="agency-apr-")
        self.root = pathlib.Path(self.tmp.name)
        self.apr = Approvals(self.root)

    def tearDown(self):
        self.tmp.cleanup()


class TestTheGate(ApprovalsTestCase):
    def test_agent_cannot_send_without_a_ticket(self):
        box = ToolBox(Config(self.root), memory=Memory(self.root))
        box.allow_network = True
        out = box.call("mail.send", {"to": "a@b.com", "subject": "hi",
                                     "body": "test"}, agent=None)
        self.assertFalse(out["ok"])
        self.assertIn("blocked", out["error"])
        self.assertIn("approval_id", out)
        staged = self.root / out["staged"]
        self.assertTrue(staged.exists(), "the exact payload must be staged for review")

    def test_blocked_payload_is_staged_verbatim(self):
        box = ToolBox(Config(self.root), memory=Memory(self.root))
        box.allow_network = True
        out = box.call("slack.post", {"text": "shipping today"}, agent=None)
        staged = json.loads((self.root / out["staged"]).read_text(encoding="utf-8"))
        self.assertEqual(staged["payload"]["text"], "shipping today")
        self.assertEqual(staged["action"], "slack.post")

    def test_approved_ticket_lets_it_through_the_gate(self):
        box = ToolBox(Config(self.root), memory=Memory(self.root))
        box.allow_network = True
        req = box.approvals.request("mail.send", {"to": "a@b.com", "subject": "hi",
                                                  "body": "test"}, agent="writer-editor")
        box.approvals.approve(req["id"], by="megan")
        out = box.call("mail.send", {"to": "a@b.com", "subject": "hi",
                                     "body": "test", "ticket": req["id"]}, agent=None)
        # the gate opened: it now fails on missing SMTP credentials, not on approval
        self.assertFalse(out["ok"])
        self.assertIn("SMTP", out["error"])
        self.assertNotIn("blocked", out["error"])

    def test_ticket_is_bound_to_the_exact_payload(self):
        box = ToolBox(Config(self.root), memory=Memory(self.root))
        box.allow_network = True
        req = box.approvals.request("mail.send", {"to": "a@b.com", "subject": "hi",
                                                  "body": "original"}, agent="x")
        box.approvals.approve(req["id"])
        out = box.call("mail.send", {"to": "a@b.com", "subject": "hi",
                                     "body": "TAMPERED", "ticket": req["id"]}, agent=None)
        self.assertFalse(out["ok"])
        self.assertIn("different payload", out["error"])

    def test_denied_ticket_stays_shut(self):
        box = ToolBox(Config(self.root), memory=Memory(self.root))
        box.allow_network = True
        req = box.approvals.request("slack.post", {"text": "no"}, agent="x")
        box.approvals.deny(req["id"], note="not this one")
        out = box.call("slack.post", {"text": "no", "ticket": req["id"]}, agent=None)
        self.assertFalse(out["ok"])
        self.assertIn("denied", out["error"])

    def test_pending_ticket_is_not_enough(self):
        box = ToolBox(Config(self.root), memory=Memory(self.root))
        box.allow_network = True
        req = box.approvals.request("slack.post", {"text": "later"}, agent="x")
        out = box.call("slack.post", {"text": "later", "ticket": req["id"]}, agent=None)
        self.assertFalse(out["ok"])
        self.assertIn("pending", out["error"])

    def test_ticket_is_single_use(self):
        box = ToolBox(Config(self.root), memory=Memory(self.root))
        box.allow_network = True
        req = box.approvals.request("slack.post", {"text": "once"}, agent="x")
        box.approvals.approve(req["id"])
        box.call("slack.post", {"text": "once", "ticket": req["id"]}, agent=None)
        again = box.call("slack.post", {"text": "once", "ticket": req["id"]},
                         agent=None)
        self.assertFalse(again["ok"])
        self.assertIn("blocked", again["error"])

    def test_a_ticket_for_one_action_cannot_unlock_another(self):
        box = ToolBox(Config(self.root), memory=Memory(self.root))
        box.allow_network = True
        req = box.approvals.request("slack.post", {"text": "x"}, agent="x")
        box.approvals.approve(req["id"])
        out = box.call("telegram.send", {"text": "x", "ticket": req["id"]}, agent=None)
        self.assertFalse(out["ok"])
        self.assertIn("blocked", out["error"])

    def test_unknown_ticket_is_rejected(self):
        box = ToolBox(Config(self.root), memory=Memory(self.root))
        box.allow_network = True
        out = box.call("slack.post", {"text": "x", "ticket": "APR-19990101-999"},
                       agent=None)
        self.assertFalse(out["ok"])
        self.assertIn("unknown approval", out["error"])

    def test_network_off_beats_everything(self):
        """Even with a ticket, no network means no send."""
        box = ToolBox(Config(self.root), memory=Memory(self.root))
        req = box.approvals.request("slack.post", {"text": "x"}, agent="x")
        box.approvals.approve(req["id"])
        out = box.call("slack.post", {"text": "x", "ticket": req["id"]}, agent=None)
        self.assertFalse(out["ok"])
        self.assertIn("network is off", out["error"])

    def test_read_only_tools_are_not_gated(self):
        box = ToolBox(Config(self.root), memory=Memory(self.root))
        box.fs_write("notes/plain.md", "no ticket needed")
        self.assertEqual(box.fs_read("notes/plain.md"), "no ticket needed")
        self.assertEqual(self.apr.stats()["total"], 0)


class TestApprovalLedger(ApprovalsTestCase):
    def test_ids_are_sequential_and_dated(self):
        a = self.apr.request("slack.post", {"text": "1"}, agent="x")
        b = self.apr.request("slack.post", {"text": "2"}, agent="x")
        self.assertTrue(a["id"].startswith("APR-"))
        self.assertEqual(a["id"].split("-")[-1], "001")
        self.assertEqual(b["id"].split("-")[-1], "002")

    def test_decisions_are_recorded_with_who_and_when(self):
        row = self.apr.request("mail.send", {"to": "a@b.com"}, agent="x")
        done = self.apr.approve(row["id"], by="megan", note="go ahead")
        self.assertEqual(done["status"], "approved")
        self.assertEqual(done["decided_by"], "megan")
        self.assertEqual(done["note"], "go ahead")
        self.assertTrue(done["decided_at"])

    def test_cannot_decide_twice(self):
        row = self.apr.request("mail.send", {"to": "a@b.com"}, agent="x")
        self.apr.approve(row["id"])
        with self.assertRaises(ValueError):
            self.apr.deny(row["id"])

    def test_unknown_id_raises(self):
        with self.assertRaises(KeyError):
            self.apr.approve("APR-19990101-001")

    def test_nothing_is_delivered_by_denying(self):
        row = self.apr.request("mail.send", {"to": "a@b.com"}, agent="x")
        self.apr.deny(row["id"])
        self.assertEqual(self.apr.pending(), [])
        self.assertEqual(self.apr.stats()["counts"]["denied"], 1)
        self.assertEqual(self.apr.stats()["counts"].get("approved", 0), 0)

    def test_digest_is_stable_and_payload_bound(self):
        one = digest("mail.send", {"to": "a@b.com", "body": "x"})
        two = digest("mail.send", {"body": "x", "to": "a@b.com"})
        three = digest("mail.send", {"to": "a@b.com", "body": "y"})
        self.assertEqual(one, two, "key order must not change the digest")
        self.assertNotEqual(one, three)
