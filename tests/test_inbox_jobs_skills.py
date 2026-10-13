"""Queues, recurrence and playbooks."""
from __future__ import annotations

import json
import time
import unittest

from tests.support import AgencyTestCase
from kernel.inbox import Inbox
from kernel.jobs import Jobs, TEMPLATES


class TestInbox(AgencyTestCase):
    def test_add_and_list(self):
        inbox = Inbox(self.root / "inbox" / "tasks.jsonl")
        row = inbox.add("Draft the LP update", priority=1)
        self.assertEqual(row["status"], "open")
        self.assertEqual(len(inbox.all()), 1)
        self.assertEqual(inbox.stats()["open"], 1)

    def test_priority_ordering(self):
        inbox = Inbox(self.root / "inbox" / "tasks.jsonl")
        inbox.add("low", priority=4)
        inbox.add("high", priority=1)
        self.assertEqual(inbox.next_open()["task"], "high")

    def test_complete_and_stats(self):
        inbox = Inbox(self.root / "inbox" / "tasks.jsonl")
        row = inbox.add("something")
        inbox.complete(row["id"], run_id="r1")
        self.assertEqual(inbox.stats()["done"], 1)
        self.assertEqual(inbox.next_open(), None)

    def test_survives_a_fresh_instance(self):
        path = self.root / "inbox" / "tasks.jsonl"
        Inbox(path).add("persist me")
        self.assertEqual(Inbox(path).all()[0]["task"], "persist me")

    def test_ids_are_sequential(self):
        inbox = Inbox(self.root / "inbox" / "tasks.jsonl")
        ids = [inbox.add("t%d" % i)["id"] for i in range(3)]
        self.assertEqual(ids, ["t001", "t002", "t003"])


class TestJobs(AgencyTestCase):
    def test_new_jobs_are_immediately_due(self):
        jobs = Jobs(self.root)
        jobs.add("morning-brief", "Write the brief", agent="chief-of-staff")
        self.assertEqual(len(jobs.due()), 1)

    def test_not_due_before_the_interval(self):
        jobs = Jobs(self.root)
        jobs.add("x", "y", every_hours=24)
        jobs.mark_run("x")
        self.assertEqual(jobs.due(), [])

    def test_due_after_the_interval(self):
        jobs = Jobs(self.root)
        jobs.add("x", "y", every_hours=1)
        jobs.mark_run("x")
        self.assertEqual(jobs.due(now=time.time() + 3601)[0]["name"], "x")

    def test_disabled_jobs_never_run(self):
        jobs = Jobs(self.root)
        jobs.add("off", "y", every_hours=1, enabled=False)
        self.assertEqual(jobs.due(now=time.time() + 99999), [])

    def test_templates_are_real(self):
        jobs = Jobs(self.root)
        for name in TEMPLATES:
            job = jobs.add(name, "", template=name)
            self.assertTrue(job.get("goal"))
            self.assertTrue(job.get("agent"))
            self.assertIn(job["agent"], self.agency.roster.names())
        self.assertEqual(len(jobs.all()), len(TEMPLATES))

    def test_mark_run_increments(self):
        jobs = Jobs(self.root)
        jobs.add("y", "goal")
        jobs.mark_run("y", run_id="r9")
        job = jobs.all()[0]
        self.assertEqual(job["runs"], 1)
        self.assertEqual(job["last_run_id"], "r9")

    def test_remove(self):
        jobs = Jobs(self.root)
        jobs.add("gone", "goal")
        self.assertEqual(jobs.remove("gone"), 1)
        self.assertEqual(jobs.all(), [])


class TestSkills(AgencyTestCase):
    def test_all_skills_load(self):
        self.assertGreaterEqual(len(self.agency.skills.skills), 12)

    def test_every_skill_has_a_description_and_triggers(self):
        for skill in self.agency.skills.skills:
            with self.subTest(skill=skill.name):
                self.assertTrue(skill.description)
                self.assertTrue(skill.triggers)
                self.assertGreater(len(skill.body), 200)

    def test_matching_by_trigger(self):
        picks = self.agency.skills.matching("write the LP update letter")
        self.assertTrue(picks)
        self.assertEqual(picks[0][0].name, "lp-update")

    def test_block_injects_the_playbook(self):
        block = self.agency.skills.block("run a diligence pass on this company")
        self.assertIn("PLAYBOOKS", block)
        self.assertIn("diligence-sprint", block)

    def test_no_playbook_is_fine(self):
        self.assertEqual(self.agency.skills.block("zzzz"), "")

    def test_get_by_name(self):
        self.assertIsNotNone(self.agency.skills.get("crisis-response"))
        self.assertIsNone(self.agency.skills.get("nope"))

    def test_playbooks_are_used_in_prompts(self):
        agent = self.agency.roster.get("lp-relations")
        messages = self.agency.build_messages(agent, "write the quarterly LP update")
        system = messages[0]["content"]
        self.assertIn("lp-update", system)
        self.assertIn("READY FOR APPROVAL", system)


if __name__ == "__main__":
    unittest.main()
