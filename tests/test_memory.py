"""Memory: the layer that decides whether this workplace knows her."""
from __future__ import annotations

import json
import unittest

from tests.support import AgencyTestCase
from kernel.memory import Memory


class TestFacts(AgencyTestCase):
    def test_profile_ships_with_sourced_facts(self):
        facts = self.agency.memory.facts()
        self.assertGreaterEqual(len(facts), 20)
        for row in facts:
            with self.subTest(fact=row.get("fact")):
                self.assertTrue(row.get("fact"))
                self.assertTrue(row.get("source"), "fact without a source")

    def test_remember_is_idempotent(self):
        memory = self.agency.memory
        before = len(memory.facts())
        memory.remember("She prefers one-page briefs.", source="test")
        memory.remember("She prefers one-page briefs.", source="test")
        self.assertEqual(len(memory.facts()), before + 1)

    def test_remember_rejects_empty(self):
        with self.assertRaises(ValueError):
            self.agency.memory.remember("   ")

    def test_search_ranks_relevant_first(self):
        memory = self.agency.memory
        memory.remember("Always attach the source URL to any LP figure.",
                        source="test")
        rows = memory.search("lp figure source")
        self.assertTrue(rows)
        self.assertIn("LP", json.dumps(rows[:3]))

    def test_corrections_outrank_plain_facts(self):
        memory = self.agency.memory
        memory.remember("CLF invests only in the United States.", source="test")
        memory.correct("CLF co-invests globally, not only in the US.",
                       about="investment geography")
        rows = memory.search("CLF invests geography")
        self.assertTrue(rows)
        self.assertIn("CORRECTION", rows[0]["fact"])

    def test_corrections_file_is_appended(self):
        self.agency.memory.correct("This is the right version.", about="a fact")
        text = (self.root / "profile" / "corrections.md").read_text(encoding="utf-8")
        self.assertIn("This is the right version.", text)

    def test_agent_notes_round_trip(self):
        memory = self.agency.memory
        memory.note("critic", "caught an unsourced number in a draft")
        notes = memory.agent_notes("critic")
        self.assertTrue(notes)
        self.assertIn("unsourced", notes[-1]["note"])


class TestContextAssembly(AgencyTestCase):
    def test_context_includes_profile_and_facts(self):
        block = self.agency.memory.build_context(agent="critic",
                                                 task="review the LP update")
        self.assertIn("WHAT YOU ALREADY KNOW", block)
        self.assertIn("profile/", block)
        self.assertIn("facts", block.lower())

    def test_context_respects_the_budget(self):
        block = self.agency.memory.build_context(agent="critic", task="x",
                                                 budget_chars=1500)
        self.assertLessEqual(len(block), 2200)

    def test_context_is_honest_when_empty(self):
        empty = Memory(self.root / "nothing-here")
        block = empty.build_context(agent="critic", task="x")
        self.assertIn("no profile yet", block)

    def test_stats_shape(self):
        stats = self.agency.memory.stats()
        for key in ("profile_files", "facts", "corrections", "agents_with_notes"):
            self.assertIn(key, stats)
        self.assertGreaterEqual(stats["facts"], 20)

    def test_task_relevance_changes_what_is_retrieved(self):
        memory = self.agency.memory
        a = memory.build_context(agent="lp-relations", task="lp letter about carry")
        b = memory.build_context(agent="hbcu-pipeline", task="hbcu student internships")
        self.assertNotEqual(a, b)


if __name__ == "__main__":
    unittest.main()
