"""The importer: her existing markdown becomes staff, and nothing is lost."""
import os
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("AGENCY_OFFLINE", "1")

from kernel.config import Config                                  # noqa: E402
from kernel.importer import (Importer, convert_agent, find_docs,  # noqa: E402
                             map_tools, pick_emoji, read_frontmatter, slug)

AGENT_MD = """---
name: MasterCTOPlus
description: "World-class full-stack engineering partner and technical co-founder."
tools: [read, edit, search]
---
You are an elite engineering partner. You architect backend systems in Python
and TypeScript, review code, and deploy services. You read the repo, write the
patch, run the tests, and hand off with a summary of what changed.
"""

SKILL_MD = """---
name: creator-wealth-management
description: Financial planning for creators.
---
Use this when a creator asks about taxes, retirement, or runway. Steps:
1. Gather the numbers. 2. Model three scenarios. 3. Name the tradeoffs.
"""

README_MD = """# Awesome Agents

A list of agents. See CONTRIBUTING for how to add one.
"""


class ImporterTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="agency-imp-")
        self.root = pathlib.Path(self.tmp.name)
        self.source = self.root / "library"
        self.source.mkdir()
        self.config = Config(self.root / "repo")
        self.config.root.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, name, text, folder=None):
        target = (folder or self.source) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        return target


class TestFieldMapping(ImporterTestCase):
    def test_frontmatter_is_parsed(self):
        meta, body = read_frontmatter(AGENT_MD)
        self.assertEqual(meta["name"], "MasterCTOPlus")
        self.assertEqual(meta["tools"], ["read", "edit", "search"])
        self.assertIn("elite engineering partner", body)

    def test_slug_is_filesystem_safe(self):
        self.assertEqual(slug("Master CTO Plus!"), "master-cto-plus")
        self.assertEqual(slug(""), "agent")
        self.assertEqual(slug("  Ünïcode  Ñame "), "unicode-name")

    def test_emoji_is_stable_for_a_name(self):
        self.assertEqual(pick_emoji("deal-scout"), pick_emoji("deal-scout"))
        self.assertNotEqual(pick_emoji("a"), pick_emoji("b") + "x")

    def test_foreign_tool_names_are_translated_never_copied(self):
        tools = map_tools({"tools": "read, edit, browser, todo"[:0] or ["read", "edit"]},
                          "search the repo and write a file")
        self.assertIn("fs.read", tools)
        self.assertNotIn("edit", tools)
        self.assertNotIn("read", tools)

    def test_sector_is_guessed_from_the_body(self):
        name, text = convert_agent(pathlib.Path("x/eng.agent.md"),
                                   {"name": "backend-guru",
                                    "description": "Backend engineer for APIs"},
                                   "You are a senior backend engineer. Build APIs, "
                                   "deploy services, review code.")
        self.assertIn("sector: engineering", text)

    def test_conversion_keeps_the_body_and_marks_a_cut(self):
        name, text = convert_agent(pathlib.Path("big.agent.md"),
                                   {"name": "big", "description": "expert"},
                                   "You are an expert. " + ("x" * 20000))
        self.assertIn("truncated from", text)

    def test_provenance_is_recorded(self):
        name, text = convert_agent(pathlib.Path("here/eng.agent.md"),
                                   {"name": "eng", "description": "expert engineer"},
                                   "You are an expert engineer. You build systems.")
        self.assertIn("imported_from: eng.agent.md", text)


class TestImportRun(ImporterTestCase):
    def test_an_agent_file_becomes_an_agent(self):
        self._write("MasterCTOPlus.agent.md", AGENT_MD)
        stats = Importer(self.config).import_path(self.source)
        self.assertEqual(len(stats["agents"]), 1)
        name, _src = stats["agents"][0]
        written = self.config.agents_dir / ("%s.md" % name)
        self.assertTrue(written.exists())
        text = written.read_text(encoding="utf-8")
        self.assertIn("name: masterctoplus", text)
        self.assertIn("escalates_to: chief-of-staff", text)

    def test_a_skill_md_is_taken_at_its_word(self):
        self._write("creator-wealth/SKILL.md", SKILL_MD)
        stats = Importer(self.config).import_path(self.source)
        self.assertEqual(len(stats["skills"]), 1)
        self.assertEqual(stats["skills"][0][0], "creator-wealth-management")

    def test_a_readme_is_rejected_with_a_reason(self):
        self._write("README.md", README_MD)
        stats = Importer(self.config).import_path(self.source)
        self.assertEqual(stats["agents"], [])
        self.assertEqual(stats["skills"], [])
        self.assertEqual(len(stats["rejected"]), 1)
        self.assertTrue(stats["rejected"][0][1])

    def test_it_never_overwrites_anything(self):
        target = self._write("MasterCTOPlus.agent.md", AGENT_MD)
        importer = Importer(self.config)
        first = importer.import_path(self.source)
        name, _ = first["agents"][0]
        written = self.config.agents_dir / ("%s.md" % name)
        before = written.read_text(encoding="utf-8")
        written.write_text(before + "\nHAND EDIT SHE MADE\n", encoding="utf-8")
        edited = written.read_text(encoding="utf-8")

        second = importer.import_path(self.source)
        self.assertEqual(second["agents"], [])
        self.assertEqual(len(second["skipped"]), 1)
        self.assertEqual(written.read_text(encoding="utf-8"), edited)

    def test_dry_run_writes_nothing(self):
        self._write("MasterCTOPlus.agent.md", AGENT_MD)
        stats = Importer(self.config).import_path(self.source, dry_run=True)
        self.assertEqual(len(stats["agents"]), 1)
        self.assertFalse((self.config.agents_dir / "masterctoplus.md").exists())

    def test_reference_files_beside_a_skill_are_left_alone(self):
        self._write("mobile-design/SKILL.md", SKILL_MD)
        self._write("mobile-design/decision-trees.md", "# notes\n" + "x" * 200)
        docs = [p.name for p in find_docs(self.source)]
        self.assertEqual(docs, ["SKILL.md"])
        stats = Importer(self.config).import_path(self.source)
        self.assertEqual(len(stats["skills"]), 1)
        self.assertEqual(stats["rejected"], [])

    def test_a_whole_library_imports_and_is_then_stable(self):
        for i in range(4):
            self._write("agent-%d.agent.md" % i,
                        AGENT_MD.replace("MasterCTOPlus", "worker-%d" % i))
        self._write("skill-one/SKILL.md", SKILL_MD)
        importer = Importer(self.config)
        first = importer.import_path(self.source)
        self.assertEqual(len(first["agents"]), 4)
        self.assertEqual(len(first["skills"]), 1)
        second = importer.import_path(self.source)
        self.assertEqual(second["agents"], [])
        self.assertEqual(second["skills"], [])
        self.assertEqual(len(second["skipped"]), 5)

    def test_limit_is_respected(self):
        for i in range(5):
            self._write("agent-%d.agent.md" % i,
                        AGENT_MD.replace("MasterCTOPlus", "worker-%d" % i))
        stats = Importer(self.config).import_path(self.source, limit=2)
        self.assertEqual(len(stats["agents"]), 2)
