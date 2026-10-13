"""Allow `python -m kernel ...` as well as `python agency.py ...`."""
from __future__ import annotations

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
