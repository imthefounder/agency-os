"""The three ways in: two double-clicks and a command line.

A launcher is the first thing anyone touches, so it fails in the most expensive
place. Three ways it has failed for real:

* ``start-megha.command`` was committed with mode 100644, so macOS answered a
  double-click with "you do not have appropriate privileges". The exec bit is
  part of the product, not packaging trivia.
* A ``.command`` with CRLF endings cannot be executed at all: the shebang
  becomes ``/usr/bin/env bash\\r`` and the shell reports a bad interpreter.
* On a Mac with no Python, ``command -v python3`` *succeeds* - Apple ships a stub
  whose only job is to offer a 2 GB Xcode download - so the launcher announced it
  was starting, then died inside Apple's installer. A launcher has to ask the
  interpreter for its version, not ask the filesystem whether the name exists.

All of it is checked here, on whichever machine runs the suite, so the person who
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

    def test_the_windows_launcher_finds_a_python_the_shell_cannot_see(self):
        """A working Python can be installed and still be unreachable by name.

        Real case (2026-10-16): ``python`` ran in a shell that had Microsoft's
        WindowsApps folder on PATH, while the launcher - started by a
        double-click, from the machine's own persisted PATH - found nothing
        named python at all and printed the install instructions. Both were
        true: a Store Python lives behind WindowsApps, and that folder is absent
        from plenty of machines' PATH. So the launcher puts the known locations
        on PATH itself, *after* everything already there, and installs nothing.
        """
        text = WINDOWS_LAUNCHER.read_text(encoding="utf-8", errors="replace")
        self.assertIn("%LOCALAPPDATA%\\Microsoft\\WindowsApps", text)
        self.assertIn("%LOCALAPPDATA%\\Programs\\Python", text)
        self.assertLess(text.index('set "PATH='), text.index("for %%P in"),
                        "PATH must be widened before anything is probed")

    def test_the_windows_launcher_uses_the_python_it_probed(self):
        """The probe must not pass on an interpreter the rest of the file cannot use.

        Probing is not the same as using: a launcher that proves python works and
        then calls a bare ``python`` on the next line reintroduces the bug it just
        checked for. Whatever answered is what runs the workspace.
        """
        text = WINDOWS_LAUNCHER.read_text(encoding="utf-8", errors="replace")
        self.assertIn('set "MEGHA_PY="', text)
        self.assertIn("if not defined MEGHA_PY", text)
        for command in ("megha.py init", "megha.py doctor", "megha.py serve"):
            self.assertIn('"%MEGHA_PY%" ' + command, text,
                          "%s must run on the interpreter that was probed" % command)
        self.assertNotIn("\npython megha.py", text.replace("\r\n", "\n"),
                         "a bare python call is the bug this guards")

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
        self.assertIn("version_info", text)     # asks it, does not assume
        self.assertIn("python.org", text)

    def test_a_launcher_asks_python_its_version_instead_of_trusting_the_name(self):
        """``command -v python3`` passes on a Mac with no Python at all.

        Apple's stub is on PATH, is executable, and cannot run a script. The only
        honest question is whether the interpreter answers a version check, so
        both launchers run one before they promise anything.
        """
        unix = UNIX_LAUNCHER.read_text(encoding="utf-8")
        self.assertIn("sys.version_info", unix)
        self.assertIn("command -v \"$candidate\"", unix,
                      "the name check must be paired with the version check")
        self.assertLess(unix.index("sys.version_info"), unix.index("starting your workplace"),
                        "the version must be settled before it says it is starting")

    def test_apples_stub_never_wins_on_path(self):
        # /usr/bin/python3 is a shim that offers Xcode. A real Python lives in
        # /usr/local/bin (python.org) or /opt/homebrew/bin (Homebrew), so those
        # go in front of it.
        text = UNIX_LAUNCHER.read_text(encoding="utf-8")
        self.assertIn("/usr/local/bin", text)
        self.assertIn("/opt/homebrew/bin", text)
        self.assertLess(text.index("export PATH="), text.index("for candidate in"))

    def test_a_mac_with_no_python_fetches_its_own_instead_of_sending_her_to_xcode(self):
        """The install story: nothing to install, nothing to approve.

        A tarball of a standalone CPython is the one path that needs no
        installer, no admin password, no Xcode and no Gatekeeper approval (curl
        downloads are not quarantined). It unpacks to python/bin/python3, which
        this file checks, and it is looked for before the download is attempted,
        so the fetch happens once in the life of the folder.
        """
        text = UNIX_LAUNCHER.read_text(encoding="utf-8")
        self.assertIn("runtime/python/bin/python3", text)
        self.assertIn("astral-sh/python-build-standalone/releases/download", text)
        self.assertIn("aarch64-apple-darwin", text)      # Apple Silicon
        self.assertIn("x86_64-apple-darwin", text)       # Intel
        self.assertIn("curl", text)
        # The fetched runtime is not source: it must never be committed.
        self.assertIn("runtime/", (ROOT / ".gitignore").read_text(encoding="utf-8"))
        # Nothing here deletes a file that was already there.
        self.assertNotIn("rm -rf runtime\n", text)

    def test_the_mac_launcher_sticks_to_tar_options_bsd_tar_has(self):
        """macOS ships bsdtar. GNU-only options fail on the machine that matters."""
        text = UNIX_LAUNCHER.read_text(encoding="utf-8")
        self.assertNotIn("--one-top-level", text,
                         "bsdtar does not support --one-top-level")

    def test_the_launcher_does_not_leave_a_half_downloaded_runtime_behind(self):
        text = UNIX_LAUNCHER.read_text(encoding="utf-8")
        self.assertIn("runtime.tmp", text)
        self.assertIn("set -o pipefail", text,
                      "a truncated curl must not look like a successful download")


if __name__ == "__main__":
    unittest.main()
