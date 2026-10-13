"""The run loop: routing, planning, delegation, review, artifacts, write-back."""
from __future__ import annotations

import json
import threading
import time
import pathlib
import unittest

from tests.support import EXPECTED_ROSTER, AgencyTestCase, make_agency


class TestSingleRun(AgencyTestCase):
    def test_single_run_completes_and_journals(self):
        out = self.agency.run("Draft a short note to a portfolio founder.",
                              mode="single")
        self.assertEqual(out["status"], "ok")
        self.assertIn("deliverable", out)
        self.assertTrue(pathlib.Path(out["transcript"]).exists())
        folder = pathlib.Path(out["folder"])
        self.assertTrue((folder / "meta.json").exists())
        self.assertTrue((folder / "deliverable.md").exists())
        self.assertTrue((folder / "artifacts").exists())

    def test_meta_records_agents_provider_and_stats(self):
        out = self.agency.run("Summarize the pipeline.", mode="single")
        meta = json.loads((pathlib.Path(out["folder"]) / "meta.json")
                          .read_text(encoding="utf-8"))
        self.assertTrue(meta["agents_used"])
        self.assertIn("provider", meta["stats"])
        self.assertEqual(meta["mode"], "single")
        self.assertGreaterEqual(meta["events"], 3)

    def test_ask_uses_an_explicit_agent(self):
        result = self.agency.ask("Review this draft.", agent_name="critic")
        self.assertEqual(result["agent"], "critic")
        self.assertTrue(result["text"])

    def test_ask_rejects_an_unknown_agent(self):
        with self.assertRaises(RuntimeError):
            self.agency.ask("x", agent_name="not-a-real-agent")


class TestTeamRun(AgencyTestCase):
    def test_team_run_uses_multiple_agents(self):
        out = self.agency.run("Prepare Monday: priorities, portfolio nudges, LP draft.",
                              mode="team", team_size=3)
        self.assertEqual(out["status"], "ok")
        self.assertGreaterEqual(len(out["meta"]["agents_used"]), 2)

    def test_artifacts_are_written_per_agent(self):
        out = self.agency.run("Prep the board pack and the LP update.", mode="team")
        artifacts = list((pathlib.Path(out["folder"]) / "artifacts").glob("*.md"))
        names = {a.name for a in artifacts}
        self.assertIn("deliverable.md", names)
        self.assertGreaterEqual(len(artifacts), 2)

    def test_every_agent_in_the_plan_is_on_the_roster(self):
        plan = self.agency.plan("write the LP update and prep the board meeting",
                                team_size=3)
        self.assertTrue(plan)
        for row in plan:
            self.assertIsNotNone(self.agency.roster.get(row["agent"]), row)

    def test_deliverable_is_self_describing(self):
        out = self.agency.run("Draft the LP update opening.", mode="single")
        self.assertIn("Produced by Agency OS", out["deliverable"])
        self.assertIn("raw transcript", out["deliverable"])


class TestBudgetAndReview(AgencyTestCase):
    def test_agent_call_budget_is_enforced(self):
        agency, root = make_agency()
        self.track(root)
        agency.budget["max_agent_calls"] = 1
        out = agency.run("Prepare everything for Monday.", mode="team", team_size=4)
        self.assertEqual(out["status"], "failed")
        self.assertIn("budget exceeded", out["deliverable"])

    def test_review_runs_and_is_journalled(self):
        out = self.agency.run("Draft a memo.", mode="single")
        events = [json.loads(line) for line in
                  pathlib.Path(out["transcript"]).read_text(encoding="utf-8").splitlines()]
        kinds = [e["kind"] for e in events]
        self.assertIn("review", kinds)
        self.assertIn("goal", kinds)
        self.assertIn("agent", kinds)

    def test_write_flag_lands_in_outbox(self):
        out = self.agency.run("Write the weekly note.", mode="single", write=True)
        path = self.root / "outbox" / ("%s.md" % out["run_id"])
        self.assertTrue(path.exists())
        self.assertIn("Produced by Agency OS", path.read_text(encoding="utf-8"))


class TestLearning(AgencyTestCase):
    def test_run_writes_notes_and_facts_back_to_memory(self):
        before = len(self.agency.memory.facts())
        self.agency.run("Draft the LP update. DECISION: send Friday.", mode="single")
        notes = list((self.root / "memory" / "agents").glob("*.jsonl"))
        self.assertTrue(notes, "no per-agent notes were written")
        self.assertGreaterEqual(len(self.agency.memory.facts()), before)

    def test_second_run_sees_the_first(self):
        self.agency.run("Review the pipeline.", mode="single")
        # a fresh agency on the same root must see the history
        from kernel.orchestrator import Agency
        from kernel.config import Config
        fresh = Agency(Config(self.root), verbose=False)
        self.assertTrue(fresh.journal.stats()["runs"] >= 1)
        self.assertTrue(fresh.router.history())


class TestFailureHandling(AgencyTestCase):
    def test_a_broken_provider_fails_the_run_but_not_the_process(self):
        agency, root = make_agency()
        self.track(root)
        agency.llm.offline = False
        agency.llm.provider = "openai"
        agency.llm.base_url = "http://127.0.0.1:9/v1"
        agency.llm.style = "openai"
        out = agency.run("Do something.", mode="single")
        self.assertEqual(out["status"], "failed")
        self.assertTrue(pathlib.Path(out["folder"]).exists())

    def test_empty_roster_is_survivable(self):
        agency, root = make_agency(with_data=False)
        self.track(root)
        out = agency.run("anything", mode="single")
        self.assertEqual(out["status"], "failed")
        self.assertIn("no agents", out["deliverable"])

    def test_status_payload_is_complete(self):
        status = self.agency.status()
        for key in ("roster", "skills", "memory", "journal", "provider", "tools"):
            self.assertIn(key, status)
        self.assertEqual(status["roster"], EXPECTED_ROSTER)


if __name__ == "__main__":
    unittest.main()


class TestAskIsAuditable(AgencyTestCase):
    """An answer nobody can audit is an answer nobody should act on."""

    def test_ask_writes_a_journal_entry(self):
        result = self.agency.ask("Summarize the one risk in the pipeline.", agent_name="chief-of-staff")
        self.assertIn("run_id", result)
        folder = pathlib.Path(result["folder"])
        self.assertTrue((folder / "meta.json").exists())
        self.assertTrue((folder / "transcript.jsonl").exists())
        self.assertTrue((folder / "artifacts" / "deliverable.md").exists())

    def test_ask_records_the_agent_it_used(self):
        result = self.agency.ask("What is queued?", agent_name="inbox-triage")
        meta = json.loads((pathlib.Path(result["folder"]) / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["stats"]["agents_used"], ["inbox-triage"])
        self.assertEqual(result["agent"], "inbox-triage")

    def test_ask_with_write_lands_in_outbox(self):
        result = self.agency.ask("Draft a one line note.", agent_name="writer-editor", write=True)
        self.assertIn("artifact", result)
        self.assertTrue(pathlib.Path(result["artifact"]).exists())
        self.assertIn("outbox", result["artifact"])

    def test_ask_can_opt_out_of_journalling(self):
        result = self.agency.ask("quick question", agent_name="researcher", journal=False)
        self.assertNotIn("run_id", result)
        self.assertTrue(result["text"])

    def test_ask_names_the_agent_in_the_run_list(self):
        self.agency.ask("standup note", agent_name="chief-of-staff")
        runs = self.agency.journal.list_runs()
        self.assertTrue(any((r.get("stats") or {}).get("agents_used") for r in runs))


class TestReviewIsRecorded(AgencyTestCase):
    """The verdict used to live only in the transcript. Now meta.json carries it."""

    def test_run_meta_has_the_verdict_and_score(self):
        out = self.agency.run("Draft a short note to a founder.", mode="single")
        review = out["meta"]["review"]
        self.assertIn("verdict", review)
        self.assertIsNotNone(review.get("score"))

    def test_ask_meta_says_it_was_not_reviewed(self):
        result = self.agency.ask("What changed this week?", agent_name="chief-of-staff")
        meta = json.loads((pathlib.Path(result["folder"]) / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["review"]["verdict"], "not reviewed")
        self.assertIsNone(meta["review"]["score"])

    def test_a_failed_run_still_records_review_keys(self):
        self.agency.budget["max_agent_calls"] = 0
        out = self.agency.run("anything", mode="single")
        self.assertEqual(out["status"], "failed")
        self.assertIsInstance(out["meta"]["review"], dict)


class TestParallelExecution(AgencyTestCase):
    """The claim is that several agents work at the same moment. These tests
    measure it instead of asserting it."""

    def _instrument(self, delay=0.25):
        """Wrap the model so we can watch simultaneous agent turns."""
        gauge = {"now": 0, "peak": 0, "calls": 0}
        lock = threading.Lock()
        real = self.agency.llm.complete

        def slow(messages, *a, **kw):
            with lock:
                gauge["now"] += 1
                gauge["calls"] += 1
                gauge["peak"] = max(gauge["peak"], gauge["now"])
            try:
                time.sleep(delay)
                return real(messages, *a, **kw)
            finally:
                with lock:
                    gauge["now"] -= 1

        self.agency.llm.complete = slow
        return gauge

    def test_agents_really_overlap(self):
        gauge = self._instrument()
        out = self.agency.run("Prepare the Monday brief: portfolio, pipeline, LP.",
                              mode="team", team_size=3)
        self.assertEqual(out["status"], "ok")
        self.assertGreaterEqual(gauge["peak"], 2,
                                "agents did not overlap - the pool is not working")

    def test_observed_concurrency_is_reported(self):
        """stats.max_concurrent measures provider calls that overlap in time,
        so the stub has to sit inside the wrapper, not outside it."""
        llm = self.agency.llm
        real_inner = llm._complete
        lock = threading.Lock()
        state = {"now": 0}

        def slow_inner(messages, *a, **kw):
            with lock:
                state["now"] += 1
            try:
                time.sleep(0.25)
                return real_inner(messages, *a, **kw)
            finally:
                with lock:
                    state["now"] -= 1

        llm._complete = slow_inner
        self.agency.run("Prepare the Monday brief.", mode="team", team_size=3)
        self.assertGreaterEqual(self.agency.llm.stats()["max_concurrent"], 2)

    def test_max_parallel_of_one_stays_serial(self):
        self.config.data["max_parallel"] = 1
        self.agency.config.data["max_parallel"] = 1
        gauge = self._instrument(delay=0.05)
        out = self.agency.run("Prepare the Monday brief.", mode="team", team_size=3)
        self.assertEqual(out["status"], "ok")
        self.assertEqual(gauge["peak"], 1)

    def test_merge_is_in_plan_order_not_completion_order(self):
        """Slowest row first: the merged output must still follow the plan."""
        agency = self.agency
        plan = [
            {"agent": "researcher", "task": "slow one"},
            {"agent": "data-ops", "task": "fast one"},
            {"agent": "writer-editor", "task": "middle one"},
        ]
        delays = {"researcher": 0.30, "data-ops": 0.02, "writer-editor": 0.15}
        seen = []

        def fake_turn(agent, task, extra="", **kw):
            time.sleep(delays[agent.name])
            seen.append(agent.name)
            return {"agent": agent.name, "text": "note from " + agent.name,
                    "tools": []}

        agency.agent_turn = fake_turn
        run = agency.journal.new_run("merge order", "team")
        turns = agency.execute_plan(plan, "goal", run)

        self.assertEqual([t["agent"] for t in turns],
                         ["researcher", "data-ops", "writer-editor"])
        self.assertNotEqual(seen, [t["agent"] for t in turns],
                            "completion order should differ from plan order here")

    def test_one_failing_row_does_not_take_down_the_run(self):
        agency = self.agency
        plan = [{"agent": "researcher", "task": "ok"},
                {"agent": "data-ops", "task": "explodes"},
                {"agent": "writer-editor", "task": "ok"}]

        def fake_turn(agent, task, extra="", **kw):
            if task == "explodes":
                raise ValueError("tool exploded")
            return {"agent": agent.name, "text": "fine", "tools": []}

        agency.agent_turn = fake_turn
        run = agency.journal.new_run("isolation", "team")
        turns = agency.execute_plan(plan, "goal", run)

        self.assertEqual(len(turns), 3)
        failed = [t for t in turns if t.get("error")]
        self.assertEqual(len(failed), 1)
        self.assertIn("tool exploded", failed[0]["error"])
        events = [json.loads(l) for l in
                  (pathlib.Path(run.dir) / "transcript.jsonl")
                  .read_text(encoding="utf-8").splitlines()]
        self.assertIn("agent_failed", [e["kind"] for e in events])
