"""Roster integrity: every agent file must load clean and be internally honest."""
from __future__ import annotations

import pathlib
import unittest

from tests.support import ROOT, ROSTER_FLOOR, AgencyTestCase
from kernel.agents import Agent, Roster, hire
from kernel.tools import ToolBox
from kernel.config import Config


class TestRoster(AgencyTestCase):
    def test_expected_roster_size(self):
        # the curated core always ships, so it must always be on the roster
        self.assertGreaterEqual(len(self.agency.roster.agents), ROSTER_FLOOR)

    def test_no_load_errors(self):
        self.assertEqual(self.agency.roster.errors, [],
                         "agent files have problems: %s" % self.agency.roster.errors)

    def test_required_fields_on_every_agent(self):
        for agent in self.agency.roster.agents:
            with self.subTest(agent=agent.name):
                self.assertTrue(agent.name)
                self.assertTrue(agent.role)
                self.assertTrue(agent.topics)
                self.assertGreater(len(agent.system_prompt()), 300)

    def test_unique_names_matching_filenames(self):
        seen = {}
        for agent in self.agency.roster.agents:
            key = agent.name.lower()
            self.assertNotIn(key, seen, "duplicate agent name %s" % key)
            seen[key] = agent
            self.assertEqual(agent.path.stem, key,
                             "file name and agent name disagree: %s" % agent.path.name)

    def test_tools_are_real(self):
        registry = set(ToolBox(Config(self.root)).registry())
        for agent in self.agency.roster.agents:
            for tool in agent.tools:
                with self.subTest(agent=agent.name, tool=tool):
                    self.assertIn(tool, registry)

    def test_escalation_targets_exist(self):
        names = set(self.agency.roster.names())
        for agent in self.agency.roster.agents:
            if agent.escalates_to:
                with self.subTest(agent=agent.name):
                    self.assertIn(agent.escalates_to, names)

    def test_every_sector_has_agents(self):
        sectors = self.agency.roster.sectors()
        for sector in ("command", "fund", "brand", "mission", "ops"):
            self.assertIn(sector, sectors)
            self.assertGreaterEqual(len(sectors[sector]), 4)

    def test_summary_is_serializable(self):
        rows = self.agency.roster.summary()
        self.assertEqual(len(rows), len(self.agency.roster.agents))
        import json
        json.dumps(rows)

    def test_get_is_case_and_at_insensitive(self):
        self.assertIsNotNone(self.agency.roster.get("@Critic"))
        self.assertIsNotNone(self.agency.roster.get("MEMO-WRITER"))
        self.assertIsNone(self.agency.roster.get("no-such-agent-xyz"))

    def test_agents_describe_their_own_deliverable(self):
        """Each prompt must say what it produces and how it refuses to guess."""
        for agent in self.agency.roster.agents:
            body = agent.system_prompt().lower()
            with self.subTest(agent=agent.name):
                self.assertTrue(
                    any(word in body for word in
                        ("deliverable", "produce", "output", "structure", "shape",
                         "you are", "you write", "you keep", "you watch", "you do")),
                    "%s does not describe its output" % agent.name)
                self.assertTrue(
                    any(word in body for word in
                        ("never invent", "never fabricate", "not invent", "unverified",
                         "source", "sourced", "does not exist", "no fabricated",
                         "never pretend", "never claim", "never guess")),
                    "%s has no truthfulness guardrail" % agent.name)


class TestHire(AgencyTestCase):
    def test_hire_writes_a_loadable_agent(self):
        path = hire(self.root / "agents", "test-specialist", role="tests things",
                    sector="ops", topics=["testing"], body=None)
        roster = Roster(self.root / "agents")
        agent = roster.get("test-specialist")
        self.assertIsNotNone(agent, roster.errors)
        self.assertEqual(agent.role, "tests things")
        self.assertIn("testing", agent.topics)

    def test_hire_refuses_to_clobber(self):
        hire(self.root / "agents", "dupe", role="x")
        with self.assertRaises(FileExistsError):
            hire(self.root / "agents", "dupe", role="x")

    def test_hire_overwrite_allowed_when_asked(self):
        hire(self.root / "agents", "dupe2", role="first")
        hire(self.root / "agents", "dupe2", role="second", overwrite=True)
        self.assertEqual(Roster(self.root / "agents").get("dupe2").role, "second")


class TestAgentValidation(unittest.TestCase):
    def test_missing_fields_are_reported(self):
        agent = Agent({"name": "x"})
        problems = agent.problems()
        self.assertTrue(any("role" in p for p in problems))
        self.assertTrue(any("topics" in p for p in problems))

    def test_short_prompt_is_flagged(self):
        agent = Agent({"name": "x", "role": "r", "topics": ["a"],
                       "system_prompt": "too short"})
        self.assertTrue(any("short" in p for p in agent.problems()))

    def test_long_prompt_passes(self):
        agent = Agent({"name": "x", "role": "r", "topics": ["a"],
                       "system_prompt": "y" * 120})
        self.assertEqual(agent.problems(), [])


if __name__ == "__main__":
    unittest.main()


class TestDataOpsHire(AgencyTestCase):
    """data-ops was added after a real run lacked an owner for raw files."""

    def test_data_ops_is_on_the_roster(self):
        agent = self.agency.roster.get("data-ops")
        self.assertIsNotNone(agent)
        self.assertEqual(agent.sector, "ops")
        self.assertEqual(agent.escalates_to, "chief-of-staff")

    def test_data_ops_has_the_intake_tools(self):
        agent = self.agency.roster.get("data-ops")
        registered = set(self.agency.tools.registry())
        self.assertTrue(set(agent.tools) <= registered, set(agent.tools) - registered)
        self.assertIn("csv.summary", agent.tools)
        self.assertIn("fs.list", agent.tools)

    def test_data_ops_refuses_to_invent_numbers(self):
        body = self.agency.roster.get("data-ops").system_prompt().lower()
        self.assertTrue("never invent" in body or "never describe a file you have not opened" in body)

    def test_data_ops_routes_data_questions(self):
        agent, _score, _reasons = self.agency.router.route(
            "Where is the portfolio tracker CSV and what columns does it have?")
        self.assertIn(agent.name, ("data-ops", "data-analyst", "portfolio-ops"))
