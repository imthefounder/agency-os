"""The YAML-subset parser: the piece that must never silently mangle an agent."""
from __future__ import annotations

import unittest

from tests.support import ROOT  # noqa: F401  (path setup)
from kernel import frontmatter


class TestScalarsAndLists(unittest.TestCase):
    def test_simple_scalars(self):
        data = frontmatter.parse("name: chief-of-staff\nrole: chief of staff")
        self.assertEqual(data["name"], "chief-of-staff")
        self.assertEqual(data["role"], "chief of staff")

    def test_types(self):
        data = frontmatter.parse("a: 1\nb: 2.5\nc: true\nd: false\ne: null")
        self.assertEqual(data["a"], 1)
        self.assertEqual(data["b"], 2.5)
        self.assertIs(data["c"], True)
        self.assertIs(data["d"], False)
        self.assertIsNone(data["e"])

    def test_inline_list(self):
        data = frontmatter.parse("topics: [memo, ic, investment]")
        self.assertEqual(data["topics"], ["memo", "ic", "investment"])

    def test_empty_inline_list(self):
        self.assertEqual(frontmatter.parse("tools: []")["tools"], [])

    def test_block_list(self):
        data = frontmatter.parse("topics:\n  - memo\n  - ic\n  - ic2\nname: x")
        self.assertEqual(data["topics"], ["memo", "ic", "ic2"])
        self.assertEqual(data["name"], "x")

    def test_nested_map(self):
        text = "routing:\n  provider: openrouter\n  fallback: [a, b]\nname: x"
        data = frontmatter.parse(text)
        self.assertEqual(data["routing"]["provider"], "openrouter")
        self.assertEqual(data["routing"]["fallback"], ["a", "b"])
        self.assertEqual(data["name"], "x")

    def test_folded_scalar(self):
        text = "system_prompt: >\n  line one\n  line two\nnext: yes"
        data = frontmatter.parse(text)
        self.assertEqual(data["system_prompt"], "line one line two")
        self.assertIs(data["next"], True)

    def test_quoted_values_keep_colons_and_hashes(self):
        data = frontmatter.parse('note: "ratio is 3:1 # not a comment"')
        self.assertEqual(data["note"], "ratio is 3:1 # not a comment")

    def test_comments_stripped_outside_quotes(self):
        data = frontmatter.parse("name: scout  # the sourcer\nemoji: *")
        self.assertEqual(data["name"], "scout")
        self.assertEqual(data["emoji"], "*")


class TestSplitFrontmatter(unittest.TestCase):
    def test_basic_split(self):
        meta, body = frontmatter.split_frontmatter("---\nname: x\n---\nthe body")
        self.assertEqual(meta["name"], "x")
        self.assertEqual(body, "the body")

    def test_missing_block_returns_empty_meta(self):
        meta, body = frontmatter.split_frontmatter("just text")
        self.assertEqual(meta, {})
        self.assertEqual(body, "just text")

    def test_crlf_and_bom_tolerated(self):
        text = "\ufeff---\r\nname: x\r\n---\r\nbody here"
        meta, body = frontmatter.split_frontmatter(text)
        self.assertEqual(meta.get("name"), "x")
        self.assertIn("body", body)

    def test_body_with_dashes_is_not_a_second_block(self):
        meta, body = frontmatter.split_frontmatter(
            "---\nname: x\n---\nline one\n---\nline two")
        self.assertEqual(meta["name"], "x")
        self.assertIn("line two", body)

    def test_round_trip_through_dump(self):
        data = {"name": "x", "topics": ["a", "b"], "nested": {"k": 1}}
        text = frontmatter.dump(data)
        back = frontmatter.parse(text)
        self.assertEqual(back["name"], "x")
        self.assertEqual(back["topics"], ["a", "b"])
        self.assertEqual(back["nested"]["k"], 1)


if __name__ == "__main__":
    unittest.main()
