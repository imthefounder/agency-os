"""Shared test helpers. Every test runs offline against a throwaway copy."""
from __future__ import annotations

import os
import pathlib
import re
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
    """Every agent file on disk, minus the folder's own README and minus any
    imported document marked `tier: reference`.

    Documents that were imported as if they were people carry `tier: reference`:
    they stay on disk and stay readable, but they are not staff, so the roster
    loader skips them. This mirrors that rule, so the invariant stays honest -
    it compares the roster against the files that are actually loadable as agents.
    """
    out = []
    for f in AGENTS_DIR.glob("*.md"):
        if f.stem.lower() in ("readme", "index"):
            continue
        head = f.read_text(encoding="utf-8", errors="replace")[:600]
        if re.search(r"(?mi)^tier:\s*reference\s*$", head):
            continue
        out.append(f)
    return len(out)


# The founding roster is a hard floor: those files ship with the repo and every one
# of them must load. Above that line the roster is machine-dependent - importing a
# library adds agents, and marking a document `tier: reference` removes one - so an
# exact equality over the generated layer is a flaky test, not a guarantee. What
# must hold on every machine is: every file that should load, loads; every agent has
# a name, role and topics; no two agents share a name. Those are asserted directly in
# test_agents.py. This is the floor, not the target.
EXPECTED_ROSTER = expected_roster()
ROSTER_FLOOR = CURATED_CORE
from kernel.orchestrator import Agency  # noqa: E402


def make_root(with_data=True):
    """A temp copy of the data folders (agents/profile/skills) plus config."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="agency-test-"))
    # `.setup.json` and `*.local.md` are this machine's own wizard state, not
    # shipped data - both are gitignored, so a fresh clone has neither. Copying
    # them in made the wizard tests assert that whoever runs them has never used
    # their own tool: finish the welcome screen once and
    # `test_finishing_is_what_stops_it_appearing_again` failed on every later
    # run, while `test_the_form_opens_pre_filled_from_the_folder` would fail the
    # first time an answer was edited. The temp workspace arrives unfinished.
    local_state = shutil.ignore_patterns(".setup.json", "*.local.md")
    for folder in ("agents", "profile", "skills", "web"):
        source = ROOT / folder
        if with_data and source.exists():
            shutil.copytree(source, tmp / folder, ignore=local_state)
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
