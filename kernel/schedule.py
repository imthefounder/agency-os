"""The tick.

Agency OS does not run a daemon in the background pretending to be busy. It
exposes one idempotent command - `agency.py jobs due` - and this module wires
that command to the operating system's own scheduler, which is the thing that
is actually good at running on a clock.

Nothing here schedules itself. `install` does it, on her say-so, and `remove`
undoes it. `describe` prints the exact line without touching anything.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

TASK_NAME = "AgencyOS-tick"


def tick_command(root, every=15):
    """The exact command the scheduler will run."""
    python = sys.executable or "python"
    return '%s "%s" jobs due --quiet' % (python, os.path.join(root, "agency.py"))


def is_windows():
    return os.name == "nt"


def describe(root, every=15):
    cmd = tick_command(root, every)
    lines = ["scheduler: %s" % ("Windows Task Scheduler" if is_windows() else "cron"),
             "task name: %s" % TASK_NAME,
             "every: %d minutes" % every,
             "command: %s" % cmd,
             "what it does: runs any job that is due, writes a run to journal/"]
    if is_windows():
        lines.append("")
        lines.append("install: schtasks /Create /TN \"%s\" /TR \"%s\" /SC MINUTE "
                     "/MO %d /F" % (TASK_NAME, cmd, every))
        lines.append("remove:  schtasks /Delete /TN \"%s\" /F" % TASK_NAME)
    else:
        lines.append("")
        lines.append("install: appends '%d * * * * %s' to your crontab (and keeps "
                     "a backup of the current one)" % (every, cmd))
    return "\n".join(lines)


def show(root):
    if is_windows():
        if not shutil.which("schtasks"):
            return "schtasks not found - this is not a Windows box?"
        try:
            out = subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME],
                                 capture_output=True, text=True, timeout=30)
        except Exception as exc:                      # noqa: BLE001
            return "could not query the scheduler: %s" % exc
        if out.returncode != 0:
            return "not installed (no task named %s)" % TASK_NAME
        return out.stdout.strip()
    try:
        out = subprocess.run(["crontab", "-l"], capture_output=True, text=True,
                             timeout=30)
    except Exception as exc:                          # noqa: BLE001
        return "could not read crontab: %s" % exc
    hits = [ln for ln in (out.stdout or "").splitlines()
            if "agency.py" in ln and "jobs" in ln]
    return "\n".join(hits) if hits else "not installed (no agency.py line in crontab)"


def install(root, every=15, verbose=True):
    cmd = tick_command(root, every)
    if is_windows():
        args = ["schtasks", "/Create", "/TN", TASK_NAME, "/TR", cmd,
                "/SC", "MINUTE", "/MO", str(every), "/F"]
        if verbose:
            print("running: %s" % " ".join(args))
        out = subprocess.run(args, capture_output=True, text=True, timeout=120)
        if out.returncode != 0:
            print("install failed: %s" % (out.stderr or out.stdout).strip())
            return 1
        print((out.stdout or "installed").strip())
        print("verify with: agency.py schedule show")
        return 0
    line = "%d * * * * %s" % (every, cmd)
    current = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    existing = current.stdout or ""
    if line in existing:
        print("already installed")
        return 0
    backup = os.path.join(root, "journal", "crontab.backup.txt")
    os.makedirs(os.path.dirname(backup), exist_ok=True)
    with open(backup, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(existing)
    if verbose:
        print("backed up current crontab to %s" % backup)
    new = existing.rstrip("\n") + ("\n" if existing.strip() else "") + line + "\n"
    out = subprocess.run(["crontab", "-"], input=new, capture_output=True,
                         text=True, timeout=60)
    if out.returncode != 0:
        print("install failed: %s" % (out.stderr or "").strip())
        return 1
    print("installed: %s" % line)
    return 0


def remove(root, verbose=True):
    if is_windows():
        args = ["schtasks", "/Delete", "/TN", TASK_NAME, "/F"]
        out = subprocess.run(args, capture_output=True, text=True, timeout=60)
        if out.returncode != 0:
            print("nothing to remove: %s" % (out.stderr or out.stdout).strip())
            return 1
        print("removed %s" % TASK_NAME)
        return 0
    current = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    kept = [ln for ln in (current.stdout or "").splitlines()
            if not ("agency.py" in ln and "jobs" in ln)]
    out = subprocess.run(["crontab", "-"], input="\n".join(kept) + "\n",
                         capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        print("remove failed: %s" % (out.stderr or "").strip())
        return 1
    print("removed %d line(s) from crontab" % ((current.stdout or "").count("agency.py")))
    return 0
