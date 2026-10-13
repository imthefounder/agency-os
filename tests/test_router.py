"""Routing must be explainable and must never silently pick nobody."""
from __future__ import annotations

import json
import unittest

from tests.support import AgencyTestCase


class TestRouting(AgencyTestCase):
    def test_explicit_address_wins(self):
        agent, score, reasons = self.agency.router.route("@critic review this memo")
        self.assertEqual(agent.name, "critic")
        self.assertTrue(any("explicitly" in r for r in reasons))

    def test_every_agent_is_addressable_by_name(self):
        for agent in self.agency.roster.agents:
            with self.subTest(agent=agent.name):
                picked, _score, _reasons = self.agency.router.route(
                    "@%s handle this" % agent.name)
                self.assertEqual(picked.name, agent.name)

    def test_topic_matching_works(self):
        cases = [
            ("write an investment memo for the IC", "memo-writer"),
            ("prepare the quarterly LP update letter", "lp-relations"),
            ("triage my inbox and draft the replies", "inbox-triage"),
            ("build the run of show for the summit", "summit-producer"),
            ("summarize this CSV of portfolio metrics", "data-analyst"),
        ]
        for task, expected in cases:
            with self.subTest(task=task):
                agent, score, reasons = self.agency.router.route(task)
                self.assertIsNotNone(agent)
                self.assertEqual(agent.name, expected,
                                 "got %s (score %.1f, %s)" % (agent.name, score, reasons))

    def test_fallback_is_a_real_agent(self):
        agent, score, reasons = self.agency.router.route("zzzz qqqq")
        self.assertIsNotNone(agent)
        self.assertEqual(agent.name, "chief-of-staff")
        self.assertTrue(any("defaulted" in r for r in reasons))

    def test_team_returns_distinct_agents(self):
        team = self.agency.router.team("prep the board meeting and the LP update", size=3)
        names = [a.name for a, _s, _r in team]
        self.assertEqual(len(names), len(set(names)))
        self.assertLessEqual(len(names), 3)

    def test_rank_is_deterministic(self):
        first = [a.name for _s, a, _r in self.agency.router.rank("draft a memo")]
        second = [a.name for _s, a, _r in self.agency.router.rank("draft a memo")]
        self.assertEqual(first, second)

    def test_history_boosts_agents_that_have_worked(self):
        out = self.agency.run("draft a memo for the IC", mode="single")
        self.assertEqual(out["status"], "ok")
        self.agency.router._history = None  # force a re-read of the journal
        _agent, _score, reasons = self.agency.router.route("draft a memo for the IC")
        self.assertTrue(any("past runs" in r for r in reasons), reasons)

    def test_reasons_are_human_readable(self):
        rows = self.agency.router.rank("write the LP quarterly update", limit=3)
        for _score, agent, reasons in rows:
            self.assertIsInstance(agent.name, str)
            self.assertIsInstance(reasons, list)
        json.dumps([[r for r in reasons] for _s, _a, reasons in rows])


if __name__ == "__main__":
    unittest.main()
