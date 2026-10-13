"""Tiny terminal UI helpers. No colorama, no rich, no deps."""
from __future__ import annotations

import os
import sys

_COLOR = None


def color_enabled():
    global _COLOR
    if _COLOR is None:
        _COLOR = (sys.stdout.isatty()
                  and os.environ.get("NO_COLOR") is None
                  and os.environ.get("AGENCY_COLOR") != "0"
                  and os.name != "nt")
    return _COLOR


def c(text, code):
    return "\033[%sm%s\033[0m" % (code, text) if color_enabled() else str(text)


def bold(text):
    return c(text, "1")


def dim(text):
    return c(text, "2")


def green(text):
    return c(text, "32")


def yellow(text):
    return c(text, "33")


def red(text):
    return c(text, "31")


def cyan(text):
    return c(text, "36")


BANNER = r"""
   _   ___ ___ ___ _  _ __   __
  /_\ / __| __/ __| \| |\ \ / /
 / _ \ (_ | _| (_ | .` | \ V /
/_/ \_\___|___\___|_|\_|  |_|
"""


def rule(char="-", width=72):
    return char * width


def kv(label, value="", width=22):
    """A quiet two-column line: label left, value dimmed right."""
    print("  %-*s %s" % (width, str(label), value))
    return value


def header(title, subtitle=""):
    print(cyan(rule("=")))
    print(bold("  " + title))
    if subtitle:
        print(dim("  " + subtitle))
    print(cyan(rule("=")))


def step(text):
    print("\n" + bold("-> " + text))


def bullet(text, symbol="."):
    print("   %s %s" % (symbol, text))


def ok(text):
    print(green("  [ok] ") + text)


def warn(text):
    print(yellow("  [warn] ") + text)


def fail(text):
    print(red("  [fail] ") + text)


def table(rows, headers=None):
    if not rows:
        return ""
    if headers:
        rows = [headers] + list(rows)
    widths = [max(len(str(row[i])) for row in rows)
              for i in range(len(rows[0]))]
    lines = []
    for idx, row in enumerate(rows):
        line = "  ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row))
        lines.append(bold(line) if headers and idx == 0 else line)
    return "\n".join(lines)
