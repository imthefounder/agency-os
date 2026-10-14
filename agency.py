#!/usr/bin/env python3
"""MegHA OS - kept as an alias.

`agency.py` was the name this went out under. It still works, byte for byte,
because scripts and habits do not like being renamed. The launcher to use is
megha.py.
"""
from __future__ import annotations

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from kernel.cli import main, make_streams_utf8  # noqa: E402

if __name__ == "__main__":
    make_streams_utf8()
    sys.exit(main())
