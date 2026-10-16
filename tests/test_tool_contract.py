"""The tool contract: what an agent is actually shown, and what reaches a deliverable.

Two failures motivated these. A tool result was cut to 1,500 characters before the agent
saw it, so no agent could ever read past the first ~1.5 KB of a file and briefs reported
"the source was not available" about pages that were on disk. And a round-limited agent
emitted its tool calls as prose, so unexecuted blocks landed in the deliverable as if they
were work. Neither is visible from the outside, which is what makes them worth a test.
"""
import unittest

from kernel.orchestrator import (MAX_TOOL_RESULT, strip_tool_blocks,
                                 tool_result_text)


class TestToolResultIsNotSilentlyCut(unittest.TestCase):
    def test_a_string_result_passes_through_whole(self):
        body = "x" * (MAX_TOOL_RESULT - 1)
        self.assertEqual(tool_result_text({"ok": True, "result": body}), body)

    def test_a_page_sized_result_survives(self):
        # 6KB is a normal vault page - the old 1,500-character cut made these unreadable.
        body = "y" * 6000
        out = tool_result_text({"ok": True, "result": body})
        self.assertEqual(len(out), 6000)
        self.assertNotIn("[truncated", out)

    def test_the_start_and_the_end_of_a_long_file_both_arrive(self):
        body = "HEAD" + ("z" * 9000) + "TAIL"
        out = tool_result_text({"ok": True, "result": body})
        self.assertTrue(out.startswith("HEAD"))
        self.assertIn("TAIL", out)

    def test_an_oversized_result_is_marked_not_silent(self):
        out = tool_result_text({"ok": True, "result": "q" * (MAX_TOOL_RESULT + 500)})
        self.assertIn("[truncated", out)
        self.assertIn("offset", out)  # tells the agent how to get the rest

    def test_an_error_is_labelled(self):
        out = tool_result_text({"ok": False, "error": "no such file: nope.md"})
        self.assertTrue(out.startswith("error:"))
        self.assertIn("nope.md", out)


class TestToolBlocksDoNotReachADeliverable(unittest.TestCase):
    def test_fenced_blocks_are_stripped(self):
        text = 'Here is the brief.\n\n```tool\n{"tool": "fs.read", "args": {"path": "a.md"}}\n```\n'
        self.assertEqual(strip_tool_blocks(text), "Here is the brief.")

    def test_a_malformed_block_is_still_stripped(self):
        # The model's JSON was broken, so the call never ran - it must not be shown as work.
        text = 'Draft follows.\n\n```tool\n{"tool": "fs.read", "args": {"path": \n```\n'
        self.assertEqual(strip_tool_blocks(text), "Draft follows.")

    def test_prose_is_left_alone(self):
        text = "Northwind is the pricing layer for attention."
        self.assertEqual(strip_tool_blocks(text), text)

    def test_an_ordinary_code_fence_survives(self):
        # A deliverable may legitimately quote code; only tool fences are removed.
        text = "Example:\n\n```python\nprint('hi')\n```"
        self.assertEqual(strip_tool_blocks(text), text)


class TestFsReadPages(unittest.TestCase):
    """Paging must read a real page off a real disk - but never the reader's.

    The page is written into a throwaway root. An earlier version of this test
    built its ToolBox from `Config()` with no argument, which points at the
    workspace the reader is actually using: it read their live page, and failed
    with a KeyError the moment that page went missing. A test may depend on
    nothing but what it made itself.
    """

    def setUp(self):
        import pathlib
        import shutil
        import tempfile

        from kernel.config import Config
        from kernel.tools import ToolBox

        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="agency-fsread-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        page = self.tmp / "vault" / "notes" / "a-long-page.md"
        page.parent.mkdir(parents=True, exist_ok=True)
        self.body = "".join("%04d line, long enough that paging has something to do\n" % i
                            for i in range(200))
        page.write_text(self.body, encoding="utf-8")
        self.box = ToolBox(Config(self.tmp))

    def test_offset_reads_the_next_window(self):
        whole = self.box.call("fs.read", {"path": "vault/notes/a-long-page.md"})["result"]
        first = self.box.call("fs.read", {"path": "vault/notes/a-long-page.md",
                                          "max_chars": 500})["result"]
        next_ = self.box.call("fs.read", {"path": "vault/notes/a-long-page.md",
                                          "offset": 500, "max_chars": 500})["result"]
        self.assertEqual(whole, self.body, "the whole page arrives, uncut")
        self.assertEqual(first, whole[:500])
        self.assertEqual(next_, whole[500:1000])

    def test_the_workspace_itself_is_never_read(self):
        # the guard for the bug above: what this test reads must live in the
        # throwaway root, never in the workspace the reader is using
        import pathlib
        resolved = pathlib.Path(self.box.config.root).resolve()
        self.assertIn("agency-fsread-", str(resolved))


if __name__ == "__main__":
    unittest.main()
