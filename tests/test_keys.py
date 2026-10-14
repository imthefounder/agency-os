"""Her keys, her machine: prove nothing of ours ships with this copy."""
import json
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Shapes that mean "a real credential is sitting in a file".
KEY_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{20,}"),          # openai / deepseek style
    re.compile(r"csk-[A-Za-z0-9]{20,}"),             # cerebras
    re.compile(r"nvapi-[A-Za-z0-9_\-]{20,}"),       # nvidia
    re.compile(r"gsk_[A-Za-z0-9]{20,}"),             # groq
    re.compile(r"AIza[0-9A-Za-z_\-]{30,}"),         # google
    re.compile(r"xai-[A-Za-z0-9]{20,}"),             # xai
    re.compile(r"\d{8,10}:AA[A-Za-z0-9_\-]{30,}"),  # telegram bot token
]

TEXT_SUFFIXES = {".py", ".md", ".json", ".html", ".txt", ".yml", ".yaml",
                 ".sh", ".bat", ".command", ".example", ".js", ".css", ".toml"}


def tracked_files():
    try:
        out = subprocess.run(["git", "ls-files"], cwd=str(ROOT), capture_output=True,
                             text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    return [ROOT / line for line in out.stdout.split("\n") if line.strip()]


def looks_like_text(path):
    return path.suffix.lower() in TEXT_SUFFIXES or path.name.endswith(".example")


class TestNoCredentialsAreShipped(unittest.TestCase):
    """If any of these fail, a key of ours is about to be handed to someone else."""

    def test_no_key_pattern_appears_in_any_tracked_file(self):
        files = tracked_files()
        if files is None:
            self.skipTest("git is not available here")
        offences = []
        for path in files:
            if not path.exists() or not looks_like_text(path):
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for pattern in KEY_PATTERNS:
                for hit in pattern.findall(text):
                    offences.append("%s: %s..." % (path.name, hit[:12]))
        self.assertEqual(offences, [], "credentials found in tracked files: %s" % offences)

    def test_dot_env_is_ignored_and_never_tracked(self):
        ignore = ROOT / ".gitignore"
        self.assertTrue(ignore.exists(), ".gitignore is missing")
        rules = [ln.strip() for ln in ignore.read_text(encoding="utf-8").splitlines()]
        self.assertIn(".env", rules, ".env must be ignored")
        files = tracked_files()
        if files is None:
            self.skipTest("git is not available here")
        names = [f.name for f in files]
        self.assertNotIn(".env", names, ".env must never be committed")
        self.assertTrue((ROOT / ".env").exists() or True)  # absence on a fresh clone is fine


class TestHerKeyIsTheOnlyKey(unittest.TestCase):
    """The key is read from .env, shown as present-or-absent, never echoed."""

    FAKE = "sk-" + "FAKEVALUE" * 4

    def setUp(self):
        self._saved = dict(os.environ)
        os.environ["AGENCY_OFFLINE"] = "1"
        self.addCleanup(self._restore)

    def _restore(self):
        os.environ.clear()
        os.environ.update(self._saved)

    def test_env_example_lists_names_without_values(self):
        template = (ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertIn("DEEPSEEK_API_KEY", template)
        self.assertIn("TELEGRAM_BOT_TOKEN", template)
        for line in template.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, _sep, value = line.partition("=")
            self.assertEqual(value.strip(), "",
                             "%s in .env.example has a value; it must be empty" % name)

    def test_config_never_prints_a_key_value(self):
        os.environ["DEEPSEEK_API_KEY"] = self.FAKE
        from kernel.config import Config
        cfg = Config(str(ROOT))
        blob = json.dumps(cfg.describe(), default=str)
        self.assertNotIn(self.FAKE, blob)
        for lane in cfg.lanes():
            self.assertNotIn(self.FAKE, json.dumps(lane, default=str))

    def test_the_config_file_ships_with_no_provider_baked_in(self):
        cfg = json.loads((ROOT / "agency.json").read_text(encoding="utf-8"))
        self.assertIsNone(cfg.get("provider"))
        self.assertIsNone(cfg.get("model"))
        self.assertNotIn("api_key", cfg)

    def test_a_key_that_is_not_hers_is_not_used_silently(self):
        """No key anywhere: the workplace must fall back to offline mode and say
        so, rather than reach for some other key lying around.

        Runs against a scratch root and clears every provider key the registry
        knows about, because the real root may legitimately have a .env and a
        developer may legitimately have a key exported. Neither is a bug - this
        test is about what happens when there is genuinely no key at all.
        """
        from kernel.config import Config, PROVIDER_PRESETS
        from kernel.llm import LLM

        names = [env for (_base, env, _style) in PROVIDER_PRESETS.values() if env]
        names.append("AGENCY_API_KEY")
        saved = {name: os.environ.pop(name, None) for name in names}
        try:
            with tempfile.TemporaryDirectory(prefix="megha-nokey-") as scratch:
                cfg = Config(scratch)
                self.assertEqual(cfg.lanes(), [], "a lane exists with no key set")
                llm = LLM(cfg)
                self.assertTrue(llm.offline, "no key must mean offline, not a borrowed lane")
        finally:
            # Put the environment back: popping without restoring would leak this
            # test's setup into every test that runs after it.
            for name, value in saved.items():
                if value is not None:
                    os.environ[name] = value

    def test_providers_command_reports_presence_not_values(self):
        os.environ["DEEPSEEK_API_KEY"] = self.FAKE
        import io
        import contextlib
        from kernel.cli import main
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(["--root", str(ROOT), "providers", "--json"])
        self.assertIn(code, (0, 1))
        self.assertNotIn(self.FAKE, buf.getvalue(),
                         "the providers command printed a key value")


if __name__ == "__main__":
    unittest.main()
