"""Taking the sample profile over: `init --fresh` and the launchers' --if-needed.

The folder ships with a sample profile - a real person's job - and every agent
call carries it. So the interview that merely wrote a `.local.md` beside it left
every prompt describing somebody else. These tests pin the replacement: the
sample is moved to archive/ (never deleted), the person's answers become the
profile, and a second start does not ask again.
"""
from __future__ import annotations

import contextlib
import io
import json
import pathlib
import shutil
import unittest

from tests.support import ROOT, make_root
from kernel import cli, onboarding
from kernel.memory import Memory

ANSWERS = {
    "self": "Kris Candler — founder building an AI operating system for Detroit businesses.",
    "world": "Detroit small business, Black tech entrepreneurship, Black Tech Saturdays.",
    "voice": "Plain, direct, no filler.",
    "goals": "1) Sign 10 businesses. 2) Ship the app. 3) Stand up the chapter.",
    "network": "Brotherhood Detroit, Black Tech Saturdays.",
    "rules": "Never invent a number. Never send anything externally without my approval.",
    "hopes": "The weekly report and the follow-up emails.",
}


def run_cli(*args, root):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = cli.main(["--root", str(root)] + list(args))
    return code, buf.getvalue()


class TestClaim(unittest.TestCase):

    def setUp(self):
        self.root = make_root()
        self.profile = self.root / "profile"

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    # ---- the folder and the launchers -----------------------------------

    def test_the_repo_ships_the_sample_marker(self):
        self.assertTrue((ROOT / "profile" / onboarding.SAMPLE_MARKER).exists(),
                        "without the marker no launcher can tell a sample from a claim")
        self.assertTrue(onboarding.needs_claim(make_root()))

    def test_both_launchers_replace_the_sample_on_the_first_run(self):
        for name in ("Start MegHA OS.bat", "start-megha.command"):
            text = (ROOT / name).read_text(encoding="utf-8", errors="replace")
            self.assertIn("megha.py init --fresh --if-needed", text,
                          "%s must replace the sample, not only a missing self.md" % name)

    # ---- the replacement itself ------------------------------------------

    def test_fresh_archives_the_sample_and_writes_yours_in_its_place(self):
        answers = self.root / "myanswers.json"
        answers.write_text(json.dumps(ANSWERS), encoding="utf-8")
        code, text = run_cli("init", "--fresh", "--yes", "--answers", str(answers),
                             root=self.root)
        self.assertEqual(code, 0, text)
        self.assertFalse(onboarding.needs_claim(self.root))
        self.assertTrue((self.profile / onboarding.OWNER_MARKER).exists())
        # every shipped answer is gone from the live profile and lives in archive/
        archived = list((self.root / "archive").glob("profile-shipped-*"))
        self.assertEqual(len(archived), 1)
        self.assertTrue((archived[0] / "self.md").exists())
        self.assertIn("Holston-Alexander",
                      (archived[0] / "self.md").read_text(encoding="utf-8"))

    def test_nothing_is_deleted_only_moved(self):
        before = sorted(p.name for p in self.profile.iterdir())
        onboarding.run_init(self.root, interactive=False, fresh=True, answers=ANSWERS)
        archived = list((self.root / "archive").glob("profile-shipped-*"))[0]
        kept = {p.name for p in archived.iterdir()}
        for name in ("self.md", "world.md", "voice.md", "goals.md",
                     "network.md", "rules.md", "corrections.md", "facts.jsonl"):
            self.assertIn(name, kept, "%s vanished instead of moving to archive/" % name)
        self.assertNotIn("Holston-Alexander",
                         (self.profile / "self.md").read_text(encoding="utf-8"))
        self.assertTrue(before, "the sample was there to begin with")

    def test_blank_answers_skip_the_question_instead_of_importing_the_sample(self):
        onboarding.run_init(self.root, interactive=False, fresh=True,
                            answers={"self": ANSWERS["self"]})
        self.assertIn("Kris Candler",
                      (self.profile / "self.md").read_text(encoding="utf-8"))
        for name in ("world.md", "goals.md", "network.md", "rules.md"):
            self.assertFalse((self.profile / name).exists(),
                             "%s was written from the sample's answer" % name)

    def test_the_sample_facts_leave_the_prompt(self):
        onboarding.run_init(self.root, interactive=False, fresh=True, answers=ANSWERS)
        memory = Memory(self.root)
        ctx = memory.build_context(agent="chief-of-staff",
                                   task="Prepare my Monday")
        self.assertIn("Kris Candler", ctx)
        self.assertNotIn("Cultural Leadership Fund", ctx)
        self.assertNotIn("Holston-Alexander", ctx)

    # ---- the launchers' flag ---------------------------------------------

    def test_if_needed_is_a_no_op_after_the_first_claim(self):
        answers = self.root / "myanswers.json"
        answers.write_text(json.dumps(ANSWERS), encoding="utf-8")
        code, text = run_cli("init", "--fresh", "--if-needed", "--yes",
                             "--answers", str(answers), root=self.root)
        self.assertEqual(code, 0, text)
        archived = list((self.root / "archive").glob("profile-shipped-*"))
        self.assertEqual(len(archived), 1)
        code, text = run_cli("init", "--fresh", "--if-needed", "--yes",
                             "--answers", str(answers), root=self.root)
        self.assertEqual(code, 0)
        self.assertEqual(text.strip(), "", "the second start must stay quiet")
        self.assertEqual(len(list((self.root / "archive").glob("profile-shipped-*"))), 1)

    def test_skipping_every_question_changes_nothing(self):
        code, text = run_cli("init", "--fresh", "--yes", root=self.root)
        self.assertEqual(code, 0, text)
        self.assertIn("no answers", text)
        self.assertFalse((self.root / "archive").exists()
                         and list((self.root / "archive").glob("profile-shipped-*")))
        self.assertIn("Holston-Alexander",
                      (self.profile / "self.md").read_text(encoding="utf-8"))
        self.assertTrue(onboarding.needs_claim(self.root))

    # ---- memory reads one file per key -----------------------------------

    def test_a_local_override_outranks_the_shipped_file(self):
        onboarding.run_init(self.root, interactive=False, fresh=False,
                            answers={"self": ANSWERS["self"]})
        self.assertTrue((self.profile / "self.local.md").exists())
        docs = dict(Memory(self.root).profile_docs())
        self.assertIn("self.local", docs)
        self.assertNotIn("self", docs,
                         "both self.md and self.local.md reached the prompt")
        ctx = Memory(self.root).build_context(agent="chief-of-staff", task="Monday")
        self.assertNotIn("Holston-Alexander", ctx)


if __name__ == "__main__":
    unittest.main()
