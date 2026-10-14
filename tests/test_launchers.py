"""The three ways in: two double-clicks and a command line.

A launcher is the first thing anyone touches, so it fails in the most expensive
place. Two ways it has failed for real:

* ``start-megha.command`` was committed with mode 100644, so macOS answered a
  double-click with "you do not have appropriate privileges". The exec bit is
  part of the product, not packaging trivia.
* A ``.command`` with CRLF endings cannot be executed at all: the shebang
  becomes ``/usr/bin/env bash\\r`` and the shell reports a bad interpreter.

Both are checked here, on whichever machine runs the suite, so the person who
gets the folder second never has to debug it.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

WINDOWS_LAUNCHER = ROOT / "Start MegHA OS.bat"
UNIX_LAUNCHER = ROOT / "start-megha.command"
COMMAND_LINE = ROOT / "megha.py"


def _git(*args):
    """Return git's output, or None when git is not usable here."""
    if not shutil.which("git") or not (ROOT / ".git").exists():
        return None
    try:
        done = subprocess.run(["git"] + list(args), cwd=str(ROOT),
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=20)
    except Exception:                                   # noqa: BLE001
        return None
    if done.returncode != 0:
        return None
    return done.stdout.decode("utf-8", "replace")


class TestLaunchers(unittest.TestCase):

    def test_all_three_ways_in_exist(self):
        # Windows double-click, macOS double-click, and the command line.
        for path in (WINDOWS_LAUNCHER, UNIX_LAUNCHER, COMMAND_LINE):
            self.assertTrue(path.exists(), "%s is missing" % path.name)

    def test_the_unix_launcher_ships_executable(self):
        """The mode bit is in git, so it survives a clone or a zip download."""
        listing = _git("ls-files", "-s", "--", UNIX_LAUNCHER.name)
        if listing is None:
            self.skipTest("git is not available here")
        self.assertIn("100755", listing.split()[0],
                      "%s is committed as %s; macOS refuses to run a .command "
                      "without the executable bit" % (UNIX_LAUNCHER.name,
                                                      listing.split()[0]))

    def test_the_python_entry_points_ship_executable_too(self):
        listing = _git("ls-files", "-s", "--", COMMAND_LINE.name, "agency.py")
        if listing is None:
            self.skipTest("git is not available here")
        for line in listing.strip().splitlines():
            self.assertIn("100755", line.split()[0],
                          "%s cannot be run as ./%s" % (line.split()[-1],
                                                        line.split()[-1]))

    def test_the_unix_launcher_is_executable_on_disk_where_that_means_something(self):
        if os.name == "nt":
            self.skipTest("no POSIX mode bits on Windows")
        self.assertTrue(os.access(str(UNIX_LAUNCHER), os.X_OK),
                        "chmod +x %s before shipping a copy" % UNIX_LAUNCHER.name)

    def test_no_carriage_returns_in_anything_a_shell_has_to_run(self):
        # A CRLF .command is unexecutable, with a confusing message: bad
        # interpreter. The .bat is left alone - cmd.exe copes either way.
        for path in (UNIX_LAUNCHER, COMMAND_LINE):
            raw = path.read_bytes()
            self.assertEqual(raw.count(b"\r\n"), 0,
                             "%s has CRLF line endings" % path.name)
            self.assertNotIn(b"\r", raw, "%s contains a raw CR" % path.name)

    def test_the_unix_launcher_is_valid_shell(self):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("no bash here to parse it with")
        done = subprocess.run([bash, "-n", str(UNIX_LAUNCHER)],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=30)
        self.assertEqual(done.returncode, 0,
                         done.stdout.decode("utf-8", "replace"))

    def test_it_starts_with_a_shebang_an_env_will_find(self):
        first = UNIX_LAUNCHER.read_bytes().splitlines()[0]
        self.assertEqual(first, b"#!/usr/bin/env bash")

    def test_a_mac_without_python_gets_a_sentence_not_a_stack_trace(self):
        text = UNIX_LAUNCHER.read_text(encoding="utf-8")
        self.assertIn("python3", text)          # it looks for the Mac name first
        self.assertIn("python.org", text)       # and says where to get it
        self.assertIn("read -r -p", text)       # and waits, so the message is read

    def test_it_runs_from_its_own_folder(self):
        # Double-clicking gives the shell whatever cwd the Finder had.
        text = UNIX_LAUNCHER.read_text(encoding="utf-8")
        self.assertIn('cd "$(dirname "$0")"', text)

    def test_the_windows_launcher_checks_for_python_too(self):
        text = WINDOWS_LAUNCHER.read_text(encoding="utf-8", errors="replace")
        self.assertIn("where python", text)
        self.assertIn("python.org", text)


if __name__ == "__main__":
    unittest.main()
