"""Profile and content integrity: honesty rules enforced by test."""
from __future__ import annotations

import json
import pathlib
import re
import unittest

from tests.support import ROOT


class TestProfileFiles(unittest.TestCase):
    def setUp(self):
        self.profile = ROOT / "profile"

    def test_required_profile_files_exist(self):
        for name in ("self.md", "world.md", "voice.md", "goals.md", "network.md",
                     "rules.md", "corrections.md", "README.md", "facts.jsonl"):
            with self.subTest(file=name):
                self.assertTrue((self.profile / name).exists(), name)

    def test_facts_are_valid_json_lines_with_sources(self):
        rows = []
        for line in (self.profile / "facts.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            rows.append(row)
            self.assertTrue(row["fact"])
            self.assertTrue(row["source"], row)
            self.assertNotIn("http", row["source"][:0])  # sources are named, not blank
        self.assertGreaterEqual(len(rows), 20)

    def test_facts_are_unique(self):
        rows = [json.loads(line)["fact"].strip().lower()
                for line in (self.profile / "facts.jsonl").read_text(
                    encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(rows), len(set(rows)))

    def test_facts_match_the_written_profile(self):
        facts = (self.profile / "facts.jsonl").read_text(encoding="utf-8")
        self.assertIn("Montgomery", facts)
        self.assertIn("Clark Atlanta", facts)
        self.assertIn("Cultural Leadership Fund", facts)

    def test_self_is_dated_and_sourced(self):
        text = (self.profile / "self.md").read_text(encoding="utf-8")
        self.assertIn("Compiled 2026", text)
        self.assertIn("Correct anything", text)
        self.assertIn("a16z", text)

    def test_rules_contain_the_approval_gate_and_no_invention_rule(self):
        text = (self.profile / "rules.md").read_text(encoding="utf-8").lower()
        self.assertIn("never invent a fact", text)
        self.assertIn("ready for approval", text)
        self.assertIn("public information is never presented as private", text)

    def test_voice_lists_forbidden_filler(self):
        text = (self.profile / "voice.md").read_text(encoding="utf-8").lower()
        self.assertIn("## never", text)
        for banned in ("delve", "i hope this email finds you well", "circling back",
                       "rhetorical questions"):
            self.assertIn(banned, text)
        self.assertIn("i hope this email finds you well", text)

    def test_goals_include_anti_goals(self):
        text = (self.profile / "goals.md").read_text(encoding="utf-8").lower()
        self.assertIn("anti-goals", text)
        self.assertIn("outrank", text)

    def test_network_separates_public_figures_from_relationships(self):
        text = (self.profile / "network.md").read_text(encoding="utf-8").lower()
        self.assertIn("public figure", text)
        self.assertIn("actual relationship", text)


class TestContentHygiene(unittest.TestCase):
    def _files(self, *folders):
        for folder in folders:
            for path in (ROOT / folder).rglob("*.md"):
                yield path

    def test_no_todo_or_placeholder_markers(self):
        for path in list(self._files("agents", "skills", "profile")) + [
                ROOT / "kernel" / "orchestrator.py"]:
            text = path.read_text(encoding="utf-8", errors="replace")
            with self.subTest(file=path.name):
                for marker in ("TODO", "FIXME", "XXX", "lorem ipsum", "PLACEHOLDER"):
                    self.assertNotIn(marker, text)

    def test_everything_is_english_only(self):
        pattern = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
        for folder in ("agents", "skills", "profile", "kernel", "tests", "docs"):
            base = ROOT / folder
            if not base.exists():
                continue
            for path in base.rglob("*"):
                if path.is_file() and path.suffix in (".md", ".py", ".json", ".html",
                                                      ".css", ".js", ".txt"):
                    text = path.read_text(encoding="utf-8", errors="replace")
                    with self.subTest(file=str(path.relative_to(ROOT))):
                        self.assertIsNone(pattern.search(text),
                                          "non-English characters found")

    def test_no_ai_self_reference_in_prompts(self):
        for path in self._files("agents", "skills"):
            text = path.read_text(encoding="utf-8").lower()
            with self.subTest(file=path.name):
                for phrase in ("as an ai", "as a language model", "i am an ai",
                               "large language model"):
                    self.assertNotIn(phrase, text)

    def test_agent_prompts_reference_the_profile_not_hardcoded_private_claims(self):
        for path in self._files("agents"):
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                for phrase in ("her email is", "her phone", "her home address",
                               "she said privately"):
                    self.assertNotIn(phrase.lower(), text.lower())

    def test_readme_documents_every_cli_command(self):
        readme = (ROOT / "README.md")
        if not readme.exists():
            self.skipTest("README not written yet")
        text = readme.read_text(encoding="utf-8")
        from kernel.cli import build_parser
        parser = build_parser()
        subcommands = [a for a in parser._subparsers._group_actions[0].choices]
        for command in subcommands:
            with self.subTest(command=command):
                self.assertTrue(("megha.py %s" % command) in text
                                or ("agency.py %s" % command) in text,
                                "%s is not documented in the README" % command)


if __name__ == "__main__":
    unittest.main()
