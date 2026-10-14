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
        self.assertEqual(strip_tool_blocks(text), text)

    def test_an_ordinary_code_fence_survives(self):
        # A deliverable may legitimately quote code; only tool fences are removed.
        text = "Example:\n\n```python\nprint('hi')\n```"
        self.assertEqual(strip_tool_blocks(text), text)


class TestFsReadPages(unittest.TestCase):
    def test_offset_reads_the_next_window(self):
        from kernel.config import Config
        from kernel.tools import ToolBox
        box = ToolBox(Config())
                                     "max_chars": 500})["result"]
                                     "offset": 500, "max_chars": 500})["result"]
        self.assertEqual(first, whole[:500])
        self.assertEqual(next_, whole[500:1000])


if __name__ == "__main__":
    unittest.main()
