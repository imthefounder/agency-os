#!/usr/bin/env python3
"""MegHA OS launcher.

    python3 megha.py                 # welcome, and how to put your key in
    python3 megha.py demo            # the whole workplace, offline, no key needed
    python3 megha.py doctor          # verify the install
    python3 megha.py serve           # dashboard on 127.0.0.1:8765
    python3 megha.py telegram        # employ it from your phone

Requires nothing but Python 3.8+. No pip install, no virtualenv, no node.
Keys live in .env, which is yours and is never committed.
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
