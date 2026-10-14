"""The service catalog has to stay honest, or it teaches the wrong lesson.

A catalog that quietly claims a Slack sync it does not have is worse than no
catalog: the operator looks for the feature, does not find it, and stops
trusting the parts that do work. These tests hold the two properties that
matter - every entry is complete and well-formed, and no entry promises a
connection the program cannot keep.
"""
import ast
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kernel import services  # noqa: E402

# Packages a stdlib-only kernel must never reach for. Not exhaustive - it is a
# tripwire for the most likely accidental imports, which is enough to catch a
# "just one HTTP call" creeping in.
THIRD_PARTY = {
    "requests", "httpx", "urllib3", "aiohttp", "slack_sdk", "boto3", "openai",
    "anthropic", "google", "googleapiclient", "pandas", "numpy", "yaml", "dotenv",
}

# Fields that would imply this program itself performs a network action.
FORBIDDEN_CONNECT_STARTS = ("fetch",)
FORBIDDEN_CONNECT_PHRASES = ("automatically syncs",)


class CatalogTest(unittest.TestCase):
    def test_every_entry_has_exactly_the_six_keys_and_non_empty_strings(self):
        for service in services.SERVICES:
            self.assertEqual(set(service), set(services.FIELDS),
                             "%r has the wrong keys" % service.get("name"))
            for field in services.FIELDS:
                value = service[field]
                self.assertIsInstance(value, str, "%s.%s is not a string" % (service["name"], field))
                self.assertTrue(value.strip(), "%s.%s is empty" % (service["name"], field))

    def test_descriptions_are_single_plain_sentences_not_marketing(self):
        """One sentence each, and no trailing whitespace. A busy partner reads
        these in a list; two sentences means the first one was not doing its job."""
        for service in services.SERVICES:
            for field in ("what", "why"):
                text = service[field]
                self.assertEqual(text, text.strip(), "%s.%s has stray whitespace" % (service["name"], field))
                self.assertTrue(text.endswith("."), "%s.%s is not a sentence" % (service["name"], field))

    def test_categories_agree_in_both_directions(self):
        known = set(services.CATEGORIES)
        used = {s["category"] for s in services.SERVICES}
        self.assertEqual(used - known, set(), "a service uses an unknown category")
        self.assertEqual(known - used, set(), "a category is declared but never used")

    def test_categories_are_unique_and_ordered(self):
        self.assertEqual(len(services.CATEGORIES), len(set(services.CATEGORIES)))
        self.assertEqual(list(services.catalog()), services.CATEGORIES)

    def test_catalog_covers_every_service_exactly_once(self):
        grouped = services.catalog()
        seen = [s["name"] for bucket in grouped.values() for s in bucket]
        self.assertEqual(sorted(seen), services.names())
        self.assertEqual(len(seen), len(set(seen)), "a service appears under two categories")
        for category, bucket in grouped.items():
            for service in bucket:
                self.assertEqual(service["category"], category)

    def test_names_are_unique_and_sorted(self):
        got = services.names()
        self.assertEqual(got, sorted(got))
        self.assertEqual(len(got), len(set(got)))
        self.assertEqual(len(got), len(services.SERVICES))

    def test_find_is_case_insensitive_and_searches_all_three_fields(self):
        self.assertEqual(services.find("CALENDLY"), services.find("calendly"))
        self.assertTrue(services.find("calendly"))
        # a term that only appears in `what`
        self.assertTrue(any(s["name"] == "Carta" for s in services.find("cap table")))
        # a term that only appears in `why`
        self.assertTrue(any(s["name"] == "Zoom" for s in services.find("board prep")))
        # nothing matches this
        self.assertEqual(services.find("zzzz-no-such-tool"), [])
        self.assertEqual(services.find(""), [])
        self.assertEqual(services.find(None), [])

    def test_the_named_anchors_are_present(self):
        present = set(services.names())
        for expected in ("Calendly", "Notion", "Slack", "Gmail", "Stripe", "Carta"):
            self.assertIn(expected, present)

    def test_no_entry_claims_a_built_in_network_client(self):
        """The honesty rule, enforced. A `connect` value describes something the
        operator can do today; it never describes a client that does not exist."""
        for service in services.SERVICES:
            connect = service["connect"]
            self.assertFalse(connect.lower().startswith(FORBIDDEN_CONNECT_STARTS),
                             "%s: connect starts with a client verb" % service["name"])
            for phrase in FORBIDDEN_CONNECT_PHRASES:
                self.assertNotIn(phrase, connect.lower(),
                                 "%s: connect overpromises" % service["name"])

    def test_docs_are_real_links(self):
        for service in services.SERVICES:
            self.assertTrue(service["docs"].startswith("https://"),
                            "%s has a non-https docs link" % service["name"])
            self.assertNotIn(" ", service["docs"], "%s has a malformed docs link" % service["name"])

    def test_the_catalog_is_ascii_and_reasonably_sized(self):
        self.assertTrue(all(ord(ch) < 128 for ch in repr(services.SERVICES)), "non-ASCII found")
        self.assertGreaterEqual(len(services.SERVICES), 40)
        self.assertLessEqual(len(services.SERVICES), 55)

    def test_module_imports_only_the_standard_library(self):
        """Parse the file rather than trusting sys.modules, which other tests
        may have polluted."""
        tree = ast.parse((ROOT / "kernel" / "services.py").read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imported.add(node.module.split(".")[0])
        self.assertEqual(imported & THIRD_PARTY, set(), "services.py imports a third-party package")


if __name__ == "__main__":
    unittest.main()
