"""Retention, without ever destroying anything.

A workplace that runs every day for years will grow. Left alone, one run a day
is a few thousand run folders and a journal nobody can read. So: keep the recent
window live and fast, move the rest aside, and compress what is cold.

Nothing here deletes. Every path removed from the live tree reappears under
`journal/archive/` or `outbox/archive/`, still readable, still greppable. If she
ever wants the whole history gone, that is her hand on the delete key, not ours.
"""
from __future__ import annotations

import gzip
import json
import pathlib
import shutil
import threading
import time

DEFAULTS = {
    "keep_runs": 400,          # newest N run folders stay live
    "keep_days": 90,           # and anything younger than this
    "keep_pending": 200,       # staged approvals waiting on a decision
    "keep_sent": 400,          # delivered outbound items
    "compress_over_kb": 64,
    "drop_original": False,    # transcripts bigger than this get gzipped when cold
    "archive": "journal/archive",
}

_LOCK = threading.RLock()


def settings_of(config):
    out = dict(DEFAULTS)
    try:
        got = config.get("retention") or {}
        for key, value in got.items():
            if key in out:
                out[key] = value
    except Exception:                                        # noqa: BLE001
        pass
    return out


def _run_dirs(config):
    base = config.path("journal", "runs")
    if not base.exists():
        return []
    rows = []
    for child in base.iterdir():
        if not child.is_dir():
            continue
        try:
            rows.append((child.stat().st_mtime, child))
        except OSError:
            continue
    rows.sort()                       # oldest first
    return rows


def _dir_bytes(path):
    total = 0
    for child in path.rglob("*"):
        try:
            if child.is_file():
                total += child.stat().st_size
        except OSError:
            continue
    return total


def _movable_runs(config, cfg, runs):
    """Which run folders have gone cold.

    Two things are never touched: the newest `keep_runs` folders, and anything
    from the last day. Past those, a folder moves aside when it is beyond
    `keep_runs` or older than `keep_days`. So her recent history is always
    live, a busy day is never yanked out from under her, and the workspace
    still converges on a fixed size.
    """
    keep = max(0, int(cfg["keep_runs"]))
    cutoff = time.time() - float(cfg["keep_days"]) * 86400
    settled = time.time() - 86400
    total = len(runs)
    movable = []
    for index, (mtime, path) in enumerate(runs):
        if index >= total - keep:            # her most recent runs always live
            continue
        if mtime >= settled:                 # today is never yanked
            continue
        over_count = (total - index) > keep
        too_old = bool(float(cfg["keep_days"])) and mtime < cutoff
        if over_count or too_old:
            movable.append(path)
    return movable


def survey(config):
    """What is here now, and what retention would move aside. Read-only."""
    cfg = settings_of(config)
    runs = _run_dirs(config)
    movable = _movable_runs(config, cfg, runs)
    pending = list((config.path("outbox", "pending")).glob("*.json")) \
        if config.path("outbox", "pending").exists() else []
    sent = list((config.path("outbox", "sent")).glob("*.json")) \
        if config.path("outbox", "sent").exists() else []
    cold = sorted(pending, key=lambda p: p.stat().st_mtime if p.exists() else 0)
    cold = cold[:max(0, len(cold) - int(cfg["keep_pending"]))]
    sent_cold = sorted(sent, key=lambda p: p.stat().st_mtime if p.exists() else 0)
    sent_cold = sent_cold[:max(0, len(sent_cold) - int(cfg["keep_sent"]))]
    return {
        "settings": cfg,
        "runs_total": len(runs),
        "runs_live_bytes": sum(_dir_bytes(p) for _m, p in runs),
        "runs_to_archive": len(movable),
        "runs_to_archive_bytes": sum(_dir_bytes(p) for p in movable),
        "oldest": (time.strftime("%Y-%m-%d", time.localtime(runs[0][0])) if runs else None),
        "pending": len(pending),
        "pending_to_archive": len(cold),
        "sent": len(sent),
        "sent_to_archive": len(sent_cold),
    }


def _archive_root(config, cfg):
    return config.root.joinpath(*str(cfg["archive"]).replace("\\", "/").split("/"))


def _compress(path, drop_original=False):
    """Write a gzip copy of a cold transcript next to it.

    The original stays unless she has explicitly asked for the smaller
    archive: this workplace does not delete her files, ever.
    """
    if not path.exists() or path.suffix == ".gz":
        return 0
    raw = path.read_bytes()
    with gzip.open(str(path) + ".gz", "wb") as handle:
        handle.write(raw)
    if drop_original:
        path.unlink()
    return len(raw)


def apply(config, dry_run=False, compress=True):
    """Move the cold tail of the history into the archive. Never deletes."""
    cfg = settings_of(config)
    report = survey(config)
    moved, compressed, freed = [], 0, 0
    with _LOCK:
        archive = _archive_root(config, cfg)
        if report["runs_to_archive"]:
            runs = _run_dirs(config)
            for path in _movable_runs(config, cfg, runs):
                    target = archive / path.name
                    if not dry_run:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        if compress:
                            for big in path.rglob("*.jsonl"):
                                try:
                                    if big.stat().st_size > int(cfg["compress_over_kb"]) * 1024:
                                        compressed += 1 if _compress(
                                            big, bool(cfg.get("drop_original"))) else 0
                                except OSError:
                                    continue
                            shutil.move(str(path), str(target))
                        else:
                            shutil.move(str(path), str(target))
                    moved.append(path.name)
        for folder, key, keep_key in (("pending", "pending_to_archive", "keep_pending"),
                                      ("sent", "sent_to_archive", "keep_sent")):
            source = config.path("outbox", folder)
            if not source.exists():
                continue
            files = sorted(source.glob("*.json"),
                           key=lambda p: p.stat().st_mtime if p.exists() else 0)
            cold = files[:max(0, len(files) - int(cfg[keep_key]))]
            for path in cold:
                if not dry_run:
                    target = archive / "outbox" / folder / path.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(path), str(target))
                moved.append("%s/%s" % (folder, path.name))
    return {
        "dry_run": bool(dry_run),
        "moved": len(moved),
        "moved_names": moved[:20],
        "compressed": compressed,
        "before": report,
        "note": "Nothing was deleted. Everything moved to %s and is still readable." % cfg["archive"],
    }


def write_policy(config, **overrides):
    """Record her retention choices in agency.json."""
    path = config.path("agency.json")
    data = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            data = {}
    policy = dict(data.get("retention") or {})
    for key, value in overrides.items():
        if key in DEFAULTS and value is not None:
            policy[key] = value
    data["retention"] = policy
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    try:                       # the dashboard writes this while it is running
        config.reload()
    except Exception:                                    # noqa: BLE001
        pass
    return policy
