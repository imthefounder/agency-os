"""Tool keys: one box per tool, and no way for the page to read a key back.

The catalogue names the variable each tool's key belongs in; the config layer
is the only thing that writes it, and it writes to a file. These tests hold the
three properties that actually matter: the names are unique, the writable set
is closed, and nothing that goes in can be read out unmasked.
"""
import pathlib
import re
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kernel.config import Config, mask_secret  # noqa: E402
from kernel.services import SERVICES, env_name, env_names  # noqa: E402


class TestEnvNames(unittest.TestCase):
    def test_every_tool_has_a_name(self):
        for service in SERVICES:
            self.assertTrue(env_name(service), service.get("name"))

    def test_names_are_unique(self):
        names = [env_name(s) for s in SERVICES]
        self.assertEqual(len(names), len(set(names)),
                         "two tools claim the same variable: %s" % sorted(
                             n for n in names if names.count(n) > 1))

    def test_names_are_shell_safe(self):
        for service in SERVICES:
            name = env_name(service)
            self.assertTrue(re.fullmatch(r"[A-Z0-9_]+", name), name)

    def test_derived_from_the_tool(self):
        self.assertEqual(env_name({"name": "Cal.com"}), "CAL_COM_API_KEY")
        self.assertEqual(env_name({"name": "Otter.ai"}), "OTTER_AI_API_KEY")
        # a slash means "either name", so the first wins rather than colliding
        self.assertEqual(env_name({"name": "Cron/Notion Calendar"}), "CRON_API_KEY")


class TestWritableSet(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.config = Config(root=self.tmp.name)
        self.env_file = pathlib.Path(self.tmp.name) / ".env"

    def test_every_tool_is_writable(self):
        for name in env_names():
            self.assertTrue(self.config.env_writable(name), name)

    def test_arbitrary_names_are_refused(self):
        for name in ("PATH", "EVIL_VAR", "AWS_SECRET_ACCESS_KEY", "LD_PRELOAD",
                     "STRIPE_API_KEY_EVIL", "API_KEY"):
            self.assertFalse(self.config.env_writable(name), name)

    def test_a_tool_key_is_written_to_the_file(self):
        out = self.config.write_env({"STRIPE_API_KEY": "sk_test_value_here"})
        self.assertIn("STRIPE_API_KEY", out["written"])
        text = self.env_file.read_text(encoding="utf-8")
        self.assertIn("STRIPE_API_KEY=sk_test_value_here", text)

    def test_a_refused_name_never_reaches_the_file(self):
        out = self.config.write_env({"EVIL_VAR": "nope"})
        self.assertIn("EVIL_VAR", out["refused"])
        self.assertNotIn("EVIL_VAR", self.env_file.read_text(encoding="utf-8"))

    def test_clearing_drops_the_secret_not_the_comment(self):
        self.config.write_env({"STRIPE_API_KEY": "sk_test_value_here"})
        self.config.write_env({"STRIPE_API_KEY": ""})
        text = self.env_file.read_text(encoding="utf-8")
        self.assertNotIn("sk_test_value_here", text)
        self.assertIn("STRIPE_API_KEY", text)


class TestMasking(unittest.TestCase):
    def test_mask_never_returns_the_value(self):
        for value in ("sk_test_value_here", "x", "a" * 200):
            masked = mask_secret(value)
            self.assertNotEqual(masked, value)
            self.assertTrue(masked)

    def test_mask_keeps_the_value_unrecoverable(self):
        value = "calendly_secret_abcdefghij"
        masked = mask_secret(value)
        # a masked string may hint at the ends; it must never carry the middle
        self.assertNotIn(value[6:-4], masked)


if __name__ == "__main__":
    unittest.main()
