"""Tools: the sandbox is the security boundary, so it gets the hardest tests."""
from __future__ import annotations

import json
import unittest
import pathlib

from tests.support import AgencyTestCase
from kernel.config import Config
from kernel.memory import Memory
from kernel.tools import ToolBox, ToolError


class TestSandbox(AgencyTestCase):
    def test_write_then_read_round_trip(self):
        box = self.agency.tools
        self.assertIn("wrote", box.fs_write("outbox/note.md", "hello"))
        self.assertEqual(box.fs_read("outbox/note.md"), "hello")

    def test_escape_attempts_are_blocked(self):
        box = self.agency.tools
        for bad in ("../outside.txt", "../../etc/passwd", "C:/Windows/win.ini",
                    "sub/../../..//escape.md"):
            with self.subTest(path=bad):
                with self.assertRaises(ToolError):
                    box.fs_read(bad)
        with self.assertRaises(ToolError):
            box.fs_write("../escape.md", "nope")

    def test_list_and_exists(self):
        box = self.agency.tools
        box.fs_write("outbox/a.md", "x")
        rows = box.fs_list("outbox", "*.md")
        self.assertTrue(any("outbox/a.md" in r for r in rows))
        self.assertTrue(box.fs_exists("outbox/a.md"))
        self.assertFalse(box.fs_exists("outbox/nope.md"))

    def test_append(self):
        box = self.agency.tools
        box.fs_write("outbox/log.txt", "one\n")
        box.fs_append("outbox/log.txt", "two\n")
        self.assertEqual(box.fs_read("outbox/log.txt"), "one\ntwo\n")

    def test_reading_missing_file_is_an_error_not_a_crash(self):
        with self.assertRaises(ToolError):
            self.agency.tools.fs_read("outbox/missing.md")


class TestToolSafety(AgencyTestCase):
    def test_shell_off_by_default(self):
        result = self.agency.tools.call("shell.run", {"command": "echo hi"})
        self.assertFalse(result["ok"])
        self.assertIn("shell is off", result["error"])

    def test_network_off_by_default(self):
        result = self.agency.tools.call("http.get", {"url": "https://example.com"})
        self.assertFalse(result["ok"])
        self.assertIn("network is off", result["error"])

    def test_network_can_be_enabled_explicitly(self):
        box = ToolBox(Config(self.root, data={"allow_network": True}))
        self.assertTrue(box.allow_network)

    def test_agent_tool_allowlist_is_enforced(self):
        agent = self.agency.roster.get("critic")
        self.assertIn("fs.read", agent.tools)
        result = self.agency.tools.call("shell.run", {"command": "echo hi"},
                                       agent=agent)
        self.assertFalse(result["ok"])

    def test_unknown_tool_is_reported_not_raised(self):
        result = self.agency.tools.call("does.not.exist", {})
        self.assertFalse(result["ok"])
        self.assertIn("unknown tool", result["error"])

    def test_bad_arguments_do_not_crash_the_run(self):
        result = self.agency.tools.call("fs.read", {"wrong_arg": 1})
        self.assertFalse(result["ok"])


class TestAnalysisTools(AgencyTestCase):
    def test_calc(self):
        self.assertEqual(self.agency.tools.calc("2*(3+4)")["value"], 14)
        self.assertEqual(self.agency.tools.calc("50%")["value"], 0.5)

    def test_calc_sanitizes_injection(self):
        with self.assertRaises(Exception):
            self.agency.tools.calc("__import__('os').system('echo pwned')")

    def test_csv_summary(self):
        self.agency.tools.fs_write(
            "outbox/p.csv",
            "company,raised,stage\nA,1200000,seed\nB,3000000,series-a\nC,500000,seed\n")
        out = self.agency.tools.csv_summary("outbox/p.csv")
        self.assertEqual(out["rows"], 3)
        cols = {c["column"]: c for c in out["columns"]}
        self.assertEqual(cols["raised"]["sum"], 4700000.0)
        self.assertEqual(cols["company"]["type"], "text")

    def test_json_query(self):
        self.agency.tools.fs_write("outbox/d.json",
                                   json.dumps({"fund": {"vintage": "III",
                                                        "lps": ["a", "b"]}}))
        self.assertEqual(
            self.agency.tools.json_query("outbox/d.json", "fund.lps.1"), "b")

    def test_text_stats(self):
        stats = self.agency.tools.call("text.stats", {"text": "one two three"})
        self.assertEqual(stats["result"]["words"], 3)

    def test_time_now(self):
        now = self.agency.tools.time_now()
        self.assertIn("local", now)
        self.assertIn("weekday", now)


class TestMemoryTools(AgencyTestCase):
    def test_memory_remember_and_search(self):
        result = self.agency.tools.call(
            "memory.remember", {"fact": "She reads briefs on her phone.",
                                "source": "test"})
        self.assertTrue(result["ok"])
        found = self.agency.tools.call("memory.search", {"query": "briefs phone"})
        self.assertTrue(found["ok"])
        self.assertTrue(any("phone" in str(f) for f in found["result"]))


class TestArgumentAliases(AgencyTestCase):
    """Real runs showed models calling fs.list with a "glob" argument. The call
    must be understood, not fail."""

    def test_fs_list_accepts_glob(self):
        self.agency.tools.fs_write("outbox/a.md", "x")
        result = self.agency.tools.call("fs.list", {"path": "outbox", "glob": "*.md"})
        self.assertTrue(result["ok"], result)
        self.assertTrue(any("a.md" in row for row in result["result"]))

    def test_fs_list_accepts_directory(self):
        result = self.agency.tools.call("fs.list", {"directory": "outbox"})
        self.assertTrue(result["ok"], result)

    def test_fs_read_accepts_file(self):
        self.agency.tools.fs_write("outbox/b.md", "hello")
        self.assertEqual(self.agency.tools.call("fs.read", {"file": "outbox/b.md"})["result"],
                         "hello")

    def test_fs_write_accepts_text_and_file(self):
        result = self.agency.tools.call("fs.write", {"file": "outbox/c.md", "text": "hi"})
        self.assertTrue(result["ok"], result)
        self.assertEqual(self.agency.tools.fs_read("outbox/c.md"), "hi")

    def test_memory_search_accepts_q(self):
        result = self.agency.tools.call("memory.search", {"q": "creator"})
        self.assertTrue(result["ok"], result)

    def test_calc_accepts_expression(self):
        self.assertEqual(self.agency.tools.call("calc", {"expression": "6*7"})["result"]["value"],
                         42)

    def test_none_values_are_dropped(self):
        result = self.agency.tools.call("fs.list", {"path": "outbox", "pattern": None})
        self.assertTrue(result["ok"], result)

    def test_bad_arguments_name_the_expected_inputs(self):
        result = self.agency.tools.call("fs.read", {"nonsense": 1})
        self.assertFalse(result["ok"])
        self.assertIn("Expected inputs", result["error"])
        self.assertIn("path", result["error"])

    def test_unknown_tool_lists_the_real_ones(self):
        result = self.agency.tools.call("fs.magic", {})
        self.assertFalse(result["ok"])
        self.assertIn("fs.read", result["error"])

    def test_failed_calls_are_recorded_with_their_error(self):
        self.agency.tools.call("fs.read", {"path": "outbox/does-not-exist.md"})
        last = self.agency.tools.calls[-1]
        self.assertFalse(last["ok"])
        self.assertIn("no such file", last["error"])

    def test_alias_table_covers_every_registered_tool(self):
        names = set(self.agency.tools.registry())
        unknown = [k for k in self.agency.tools.ALIASES if k not in names]
        self.assertEqual(unknown, [], "aliases for tools that do not exist")


class TestToolLoopParsing(AgencyTestCase):
    def test_parses_a_fenced_tool_call(self):
        text = 'blah\n```tool\n{"tool": "fs.write", "args": {"path": "x.md", "content": "hi"}}\n```\n'
        calls = self.agency.tools.parse_calls(text)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["tool"], "fs.write")
        self.assertEqual(calls[0]["args"]["path"], "x.md")

    def test_ignores_prose_and_malformed_blocks(self):
        self.assertEqual(self.agency.tools.parse_calls("no tools here"), [])
        self.assertEqual(self.agency.tools.parse_calls("```tool\nnot json\n```"), [])

    def test_describe_lists_every_tool_with_a_shape(self):
        rows = self.agency.tools.describe()
        self.assertGreaterEqual(len(rows), 12)
        for row in rows:
            self.assertTrue(row["description"])
            self.assertIsInstance(row["args"], dict)

    def test_calls_are_recorded_for_the_transcript(self):
        self.agency.tools.call("time.now", {})
        self.assertTrue(self.agency.tools.calls)
        self.assertEqual(self.agency.tools.calls[-1]["tool"], "time.now")


if __name__ == "__main__":
    unittest.main()


class TestWriteScope(AgencyTestCase):
    """A dial, not a hope: where an agent is allowed to write."""

    def test_repo_scope_blocks_the_audit_trail(self):
        box = ToolBox(self.config, memory=self.agency.memory)
        self.assertEqual(box.write_scope, "repo")
        with self.assertRaises(Exception):
            box.fs_write("journal/runs/forged/meta.json", "x")

    def test_repo_scope_blocks_git(self):
        box = ToolBox(self.config, memory=self.agency.memory)
        with self.assertRaises(Exception):
            box.fs_write(".git/hooks/post-commit", "x")

    def test_repo_scope_allows_normal_work(self):
        box = ToolBox(self.config, memory=self.agency.memory)
        box.fs_write("outbox/x.md", "fine")
        box.fs_write("notes/x.md", "fine")
        self.assertTrue((pathlib.Path(self.config.root) / "notes" / "x.md").exists())

    def test_outbox_scope_confines_agents(self):
        self.config.data["write_scope"] = "outbox"
        box = ToolBox(self.config, memory=self.agency.memory)
        box.fs_write("outbox/ok.md", "fine")
        with self.assertRaises(Exception):
            box.fs_write("notes/nope.md", "x")
        with self.assertRaises(Exception):
            box.fs_append("kernel/cli.py", "x")

    def test_scope_shows_up_in_the_tools_view(self):
        self.config.data["write_scope"] = "outbox"
        box = ToolBox(self.config, memory=self.agency.memory)
        self.assertEqual(box.write_scope, "outbox")


class TestSearchRelevance(AgencyTestCase):
    """Proximity is not relevance.

    The first live run of the keyless search asked for a person by full name and
    came back with a pop singer and a horror film, because the results page was
    served in another language and the only word the engine matched on was the
    first one. The same shape of failure produced Merriam-Webster's definition
    of "cultural" for a three-word organisation name. A results page that answers
    a different question must not be handed back under the heading "results".
    """

    QUERY = "Ada Lovelace Institute annual review"

    JUNK = [
        {"title": "Ada (programming language) - Wikipedia",
         "url": "https://en.wikipedia.org/wiki/Ada_(programming_language)",
         "snippet": "Ada is a structured, statically typed programming language"},
        {"title": "ADA - American Diabetes Association",
         "url": "https://diabetes.org/", "snippet": "leading the fight against diabetes"},
    ]

    def test_junk_is_dropped(self):
        rows = self.JUNK + [
            {"title": "Ada Lovelace Institute - Annual Review",
             "url": "https://www.adalovelaceinstitute.org/report/annual-review/",
             "snippet": "the Institute's review of the year in data and AI policy"},
        ]
        kept = ToolBox._relevance(rows, self.QUERY, 5)
        self.assertEqual(len(kept), 1)
        self.assertIn("adalovelaceinstitute.org", kept[0]["url"])

    def test_a_page_that_matches_nothing_returns_nothing(self):
        # The caller moves to the next engine on an empty list. Returning the
        # junk instead would make "the search worked" a lie.
        self.assertEqual(ToolBox._relevance(self.JUNK, self.QUERY, 5), [])

    def test_better_matches_come_first(self):
        rows = [
            {"title": "Lovelace Institute news", "url": "https://x.example/a",
             "snippet": "annual"},
            {"title": "Ada Lovelace Institute annual review 2026",
             "url": "https://y.example/b", "snippet": "Institute"},
        ]
        kept = ToolBox._relevance(rows, self.QUERY, 2)
        self.assertEqual([r["url"] for r in kept], ["https://y.example/b", "https://x.example/a"])

    def test_one_word_query_keeps_one_word_matches(self):
        rows = [{"title": "Northwind", "url": "https://northwind.example", "snippet": ""}]
        self.assertEqual(len(ToolBox._relevance(rows, "northwind", 5)), 1)

    def test_limit_is_respected(self):
        rows = [{"title": "northwind news %d" % i, "url": "https://m%d.example" % i,
                 "snippet": ""} for i in range(9)]
        self.assertEqual(len(ToolBox._relevance(rows, "northwind", 4)), 4)

    def test_a_query_with_no_usable_words_does_not_discard_the_page(self):
        rows = [{"title": "x", "url": "https://a.example", "snippet": ""}]
        self.assertEqual(ToolBox._relevance(rows, "a to", 5), rows)
