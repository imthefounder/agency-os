#!/usr/bin/env python3
"""Agency OS launcher.

    python3 agency.py            # welcome + quickstart
    python3 agency.py demo       # full workplace run, no API key needed
    python3 agency.py doctor     # verify the install

Requires nothing but Python 3.8+. No pip install, no virtualenv, no node.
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
