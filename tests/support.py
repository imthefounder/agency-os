"""Shared test helpers. Every test runs offline against a throwaway copy."""
from __future__ import annotations

import os
import pathlib
import shutil
import sys
import tempfile
import unittest

os.environ["AGENCY_OFFLINE"] = "1"
os.environ["NO_COLOR"] = "1"

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kernel.config import Config  # noqa: E402

# The roster is expected to GROW (she imports her own libraries into it), so the
# count is derived from what is on disk rather than frozen at the founding 29.
# That still catches the real failure modes - a file that failed to parse, two
# files claiming the same name - without breaking every time staff are added.
CURATED_CORE = 29  # the hand-written founding roster
AGENTS_DIR = ROOT / "agents"


def expected_roster():
    """Every agent file on disk, minus the folder's own README."""
    return len([f for f in AGENTS_DIR.glob("*.md")
                if f.stem.lower() not in ("readme", "index")])


EXPECTED_ROSTER = expected_roster()
from kernel.orchestrator import Agency  # noqa: E402


def make_root(with_data=True):
    """A temp copy of the data folders (agents/profile/skills) plus config."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="agency-test-"))
    for folder in ("agents", "profile", "skills", "web"):
        source = ROOT / folder
        if with_data and source.exists():
            shutil.copytree(source, tmp / folder)
    (tmp / "outbox").mkdir(exist_ok=True)
    return tmp


def make_agency(with_data=True, **config_overrides):
    root = make_root(with_data)
    config = Config(root, data=dict(config_overrides))
    agency = Agency(config, verbose=False)
    return agency, root


class AgencyTestCase(unittest.TestCase):
    """Base class: temp workspace, cleaned up afterwards."""

    with_data = True
    config_overrides = {}

    def setUp(self):
        self.agency, self.root = make_agency(self.with_data,
                                             **self.config_overrides)
        self.config = self.agency.config
        self.tmpdirs = [self.root]

    def tearDown(self):
        for path in self.tmpdirs:
            shutil.rmtree(path, ignore_errors=True)

    def track(self, path):
        self.tmpdirs.append(pathlib.Path(path))
        return path
