"""Failover, the Telegram adapter, and the scheduler line.

No network is used anywhere in here: the transport is injected, so these tests
are about behaviour, not about having a live key.
"""
import json
import os
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("AGENCY_OFFLINE", "1")

from kernel.config import Config                                # noqa: E402
from kernel.llm import LLM, LLMError                            # noqa: E402
from kernel.schedule import describe, tick_command, TASK_NAME    # noqa: E402
from kernel.telegram import TelegramBot, parse_command           # noqa: E402


class TestLaneFailover(unittest.TestCase):
    """A dead key must not stop the work."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="agency-lane-")
        self.root = pathlib.Path(self.tmp.name)
        self.config = Config(self.root)
        self.config.data.update({"provider": "cerebras", "offline": False})
        os.environ.pop("AGENCY_OFFLINE", None)

    def tearDown(self):
        os.environ["AGENCY_OFFLINE"] = "1"
        self.tmp.cleanup()

    def _two_lanes(self):
        self.config.lanes = lambda: [
            {"name": "dead", "base_url": "http://x", "style": "openai",
             "key": "k1", "model": "m1"},
            {"name": "live", "base_url": "http://y", "style": "openai",
             "key": "k2", "model": "m2"},
        ]

    def test_it_walks_to_the_next_lane(self):
        self._two_lanes()
        client = LLM(self.config)
        tries = []

        def fake_request(messages, model, *a, **kw):
            tries.append(model)
            if model == "m1":
                raise RuntimeError("403 error code: 1010")
            return "pong"

        client._request = fake_request
        self.assertEqual(client.complete([{"role": "user", "content": "hi"}]), "pong")
        self.assertEqual(tries, ["m1", "m2"])
        self.assertEqual(client.stats()["lane"], "live")

    def test_the_dead_lane_is_recorded_not_hidden(self):
        self._two_lanes()
        client = LLM(self.config)
        client._request = lambda m, model, *a, **kw: (_ for _ in ()).throw(
            RuntimeError("403 error code: 1010")) if model == "m1" else "ok"
        client.complete([{"role": "user", "content": "hi"}])
        failures = client.stats()["lane_failures"]
        self.assertEqual(len(failures), 1)
        self.assertIn("dead", failures[0])
        self.assertIn("1010", failures[0])

    def test_all_lanes_dead_says_so_plainly(self):
        self._two_lanes()
        client = LLM(self.config)

        def boom(messages, model, *a, **kw):
            raise RuntimeError("403 no")

        client._request = boom
        with self.assertRaises(LLMError) as caught:
            client.complete([{"role": "user", "content": "hi"}])
        self.assertIn("every lane failed", str(caught.exception))
        self.assertIn("2 tried", str(caught.exception))

    def test_single_lane_still_retries(self):
        self.config.lanes = lambda: [
            {"name": "solo", "base_url": "http://x", "style": "openai",
             "key": "k", "model": "m"}]
        client = LLM(self.config)
        calls = {"n": 0}

        def flaky(messages, model, *a, **kw):
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("429 slow down")
            return "recovered"

        client._request = flaky
        self.assertEqual(client.complete([{"role": "user", "content": "hi"}]),
                         "recovered")
        self.assertEqual(calls["n"], 2)

    def test_lanes_only_include_keys_that_exist(self):
        self.config.data.pop("provider", None)
        self.config.data["offline"] = False
        self.config._env_file = {"DEEPSEEK_API_KEY": "sk-test-value",
                                 "GROQ_API_KEY": ""}
        names = [l["name"] for l in self.config.lanes()]
        self.assertIn("deepseek", names)
        self.assertNotIn("groq", names)


class TestCommandParsing(unittest.TestCase):
    def test_plain_text_is_a_question(self):
        self.assertEqual(parse_command("draft an LP update"),
                         ("ask", "draft an LP update"))

    def test_slash_commands(self):
        self.assertEqual(parse_command("/team plan the offsite"),
                         ("team", "plan the offsite"))

    def test_bot_suffix_is_stripped(self):
        self.assertEqual(parse_command("/ask@my_bot hello"), ("ask", "hello"))

    def test_at_agent_is_an_ask(self):
        cmd, arg = parse_command("@deal-scout find me three HBCU founders")
        self.assertEqual(cmd, "ask")
        self.assertTrue(arg.startswith("@deal-scout"))

    def test_empty(self):
        self.assertEqual(parse_command("   "), ("", ""))


class FakeRunner(object):
    def __init__(self, result=None, fail=False):
        self.started = []
        self.result = result or {"deliverable": "here is the memo",
                                 "agent": "writer-editor", "id": "run-1"}
        self.fail = fail

    def start(self, goal, mode="team", team_size=3, agent=None):
        self.started.append({"goal": goal, "mode": mode})
        return "job-1"

    def get(self, job_id):
        if self.fail:
            return {"status": "failed", "error": "budget exceeded"}
        return {"status": "done", "result": self.result}


class TestTelegramAdapter(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="agency-tg-")
        self.root = pathlib.Path(self.tmp.name)
        self.config = Config(self.root)
        self.sent = []
        os.environ["AGENCY_TELEGRAM_CHAT_ID"] = "777"
        self.bot = TelegramBot(self.config, api=lambda m, **kw: {"result": []},
                               sender=lambda chat, text: self.sent.append((chat, text)))
        self.runner = FakeRunner()

    def tearDown(self):
        os.environ.pop("AGENCY_TELEGRAM_CHAT_ID", None)
        self.tmp.cleanup()

    def _update(self, text, chat="777", uid=1):
        return {"update_id": uid,
                "message": {"message_id": uid, "text": text,
                            "chat": {"id": int(chat)}}}

    def test_a_question_becomes_a_real_run(self):
        reply = self.bot.handle(self._update("draft the LP note"), self.runner)
        self.assertEqual(self.runner.started, [{"goal": "draft the LP note",
                                                "mode": "single"}])
        self.assertIn("here is the memo", reply)

    def test_team_command_runs_the_team(self):
        self.bot.handle(self._update("/team plan the offsite"), self.runner)
        self.assertEqual(self.runner.started[0]["mode"], "team")

    def test_strangers_are_ignored(self):
        reply = self.bot.handle(self._update("who are you?", chat="999"), self.runner)
        self.assertIsNone(reply)
        self.assertEqual(self.runner.started, [])
        self.assertEqual(self.sent, [])
        self.assertEqual(self.bot.seen, 1)

    def test_approvals_command_lists_what_is_waiting(self):
        from kernel.approvals import Approvals
        Approvals(self.root).request("mail.send", {"to": "a@b.com"}, agent="writer")
        reply = self.bot.dispatch("approvals", "", "777", self.runner)
        self.assertIn("APR-", reply)
        self.assertIn("mail.send", reply)

    def test_approve_from_the_phone_releases_it(self):
        from kernel.approvals import Approvals
        row = Approvals(self.root).request("slack.post", {"text": "go"}, agent="x")
        reply = self.bot.dispatch("approve", row["id"], "777", self.runner)
        self.assertIn("released", reply)
        self.assertEqual(Approvals(self.root).get(row["id"])["status"], "approved")

    def test_deny_from_the_phone(self):
        from kernel.approvals import Approvals
        row = Approvals(self.root).request("slack.post", {"text": "go"}, agent="x")
        reply = self.bot.dispatch("deny", row["id"], "777", self.runner)
        self.assertIn("denied", reply)
        self.assertEqual(Approvals(self.root).get(row["id"])["status"], "denied")

    def test_a_failed_run_is_reported_not_hidden(self):
        reply = self.bot.handle(self._update("do the thing"), FakeRunner(fail=True))
        self.assertIn("failed", reply)
        self.assertIn("budget exceeded", reply)

    def test_agents_list_shows_the_roster(self):
        """Point the roster at the shipped agents, not the empty temp dir."""
        self.bot.config = Config(ROOT)
        reply = self.bot.dispatch("agents", "", "777", self.runner)
        self.assertIn("chief-of-staff", reply)

    def test_long_deliverables_get_chunked(self):
        long_text = "x" * 9000
        self.bot.send("777", long_text)
        self.assertEqual(len(self.sent), 3)
        self.assertTrue(all(len(t) <= 3800 for _c, t in self.sent))

    def test_it_refuses_to_start_without_an_allowlist(self):
        os.environ.pop("AGENCY_TELEGRAM_CHAT_ID", None)
        bot = TelegramBot(self.config, api=lambda m, **kw: {"result": []},
                          sender=lambda c, t: None)
        from kernel.telegram import TelegramError
        with self.assertRaises(TelegramError):
            bot.run_forever(self.runner, verbose=False, once=True)

    def test_once_mode_processes_updates_and_stops(self):
        updates = [self._update("hi", uid=5), self._update("/status", uid=6)]
        bot = TelegramBot(self.config, api=lambda m, **kw: {"result": updates},
                          sender=lambda c, t: self.sent.append((c, t)))
        bot.run_forever(self.runner, verbose=False, once=True)
        self.assertEqual(bot.seen, 2)
        self.assertEqual(bot.offset, 7)
        self.assertEqual(len(self.runner.started), 1)


class TestSchedulerLine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="agency-sched-")
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_tick_command_points_at_jobs_due(self):
        cmd = tick_command(self.root)
        self.assertIn("agency.py", cmd)
        self.assertIn("jobs due", cmd)

    def test_describe_prints_the_line_without_installing(self):
        text = describe(self.root, every=10)
        self.assertIn(TASK_NAME, text)
        self.assertIn("10 minutes", text)
        self.assertIn("jobs due", text)
        self.assertIn("remove", text)

    def test_describe_mentions_what_it_runs(self):
        text = describe(self.root)
        self.assertIn("writes a run to journal/", text)
