"""vault — a self-maintaining knowledge base.

A port of the "second brain" pattern into MegHA OS. A vault is a folder of
markdown pages joined by `[[wikilinks]]`. It only stays useful if it is
maintained, so maintenance is a first-class part of the system here rather than
an afterthought.

The design rule carried over from the original, and the reason it is safe to let
agents near it: WRITE ASYMMETRY.

  * the two agents that WRITE (ingestor, linker) have the narrowest instructions
  * the agents that ANALYSE (reviewer, graph-analyst) are read-only
  * the agent that proposes removals (curator) is read-only by design

A bad analysis run therefore cannot damage the vault, and every content change
traces back to an ingest or a link pass in the git history.

This module is the read-only intelligence behind that: it measures the vault and
reports what a maintainer should look at. It never edits a page. The single thing
it is able to write is the maintenance log, and only when asked.

Zero dependencies: standard library only, like the rest of the kernel.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
from collections import Counter

LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")
TYPE = re.compile(r"^type:\s*(\S+)", re.M)
ALIASES = re.compile(r"^aliases:\s*\[(.*?)\]", re.M)

# Folders that hold tooling or raw intake, not knowledge.
SKIP_DIRS = {"node_modules", "raw", "templates", "scripts", "__pycache__", ".git"}

# Navigation and logs are pages for link-resolution purposes, but they are never
# reported as orphans or stubs — they exist to connect and to record, not to be
# pointed at.
EXEMPT = {"index.md", "log.md", "readme.md"}

# A page below this many words is a stub: an intention that was never filled in.
STUB_WORDS = 40

# Where the vault lives relative to the repo root.
DEFAULT_REL = "vault"


# --------------------------------------------------------------------------
# reading
# --------------------------------------------------------------------------
def _is_page(name):
    return name.endswith(".md")


def _prune(dirnames):
    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]


def collect(root):
    """Read every page in the vault. Returns {abs_path: text}. Read-only."""
    pages = {}
    for dirpath, dirnames, filenames in os.walk(root):
        _prune(dirnames)
        for name in filenames:
            if _is_page(name):
                path = os.path.join(dirpath, name)
                try:
                    with open(path, encoding="utf-8", errors="replace") as fh:
                        pages[path] = fh.read()
                except OSError:
                    continue
    return pages


def _aliases(text):
    """Frontmatter aliases, so a page can be linked by more than its filename."""
    m = re.search(r"^---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return []
    a = ALIASES.search(m.group(1))
    if not a:
        return []
    return [x.strip().strip("\"'") for x in a.group(1).split(",") if x.strip()]


def name_index(pages):
    """Map every linkable name (filename stem or alias) to its page."""
    names = {}
    for path, text in pages.items():
        stem = os.path.splitext(os.path.basename(path))[0].lower()
        names.setdefault(stem, path)
        for alias in _aliases(text):
            names.setdefault(alias.lower(), path)
    return names


# --------------------------------------------------------------------------
# measuring
# --------------------------------------------------------------------------
def _rel(path, root):
    """A path as a reader would write it: forward slashes, always."""
    return os.path.relpath(path, root).replace(os.sep, "/")


def analyse(root):
    """Measure the vault. Read-only; returns a plain dict so callers can --json it."""
    pages = collect(root)
    names = name_index(pages)

    types = Counter()
    outbound = {p: set() for p in pages}
    inbound = {p: set() for p in pages}
    broken = []

    for path, text in pages.items():
        m = TYPE.search(text)
        types[m.group(1) if m else "untyped"] += 1
        for target in LINK.findall(text):
            dest = names.get(target.strip().lower())
            if dest is None:
                broken.append((_rel(path, root), target.strip()))
            elif dest != path:
                outbound[path].add(dest)
                inbound[dest].add(path)

    def exempt(p):
        return os.path.basename(p).lower() in EXEMPT

    orphans = sorted(_rel(p, root) for p in pages
                     if not inbound[p] and not exempt(p))
    stubs = sorted(_rel(p, root) for p, t in pages.items()
                   if len(t.split()) < STUB_WORDS and not exempt(p))
    links = sum(len(v) for v in outbound.values())
    words = sum(len(t.split()) for t in pages.values())
    n = len(pages)

    return {
        "root": root,
        "pages": n,
        "types": dict(types.most_common()),
        "words": words,
        "links": links,
        "avg_degree": round(links / n, 2) if n else 0.0,
        "orphans": orphans,
        "orphan_rate": round(100 * len(orphans) / n, 1) if n else 0.0,
        "stubs": stubs,
        "broken": broken,
        "most_linked": [
            (_rel(p, root), len(inbound[p]))
            for p in sorted(inbound, key=lambda k: -len(inbound[k]))[:10]
            if inbound[p]
        ],
    }


def verdict(h):
    """One line a maintainer can act on. The orphan rate is the leading signal:
    a rising orphan rate means ingestion is running without linking, which is the
    usual way a vault quietly stops being useful."""
    if not h["pages"]:
        return "empty", "no pages yet — hand material to the vault-ingestor"
    if h["broken"]:
        return "broken links", f"{len(h['broken'])} link(s) point at pages that do not exist"
    if h["orphan_rate"] > 40:
        return "needs linking", (f"{h['orphan_rate']}% of pages have no inbound link "
                                 "— run the vault-linker")
    if h["orphan_rate"] > 20:
        return "caution", f"{h['orphan_rate']}% orphans, {len(h['stubs'])} stub(s)"
    return "healthy", f"{h['pages']} pages, avg {h['avg_degree']} links each"


def report(root):
    """Human-readable health report."""
    h = analyse(root)
    state, why = verdict(h)
    out = [f"vault:         {h['root']}", f"state:         {state} — {why}", "",
           f"pages          {h['pages']}"]
    for t, c in h["types"].items():
        out.append(f"  {t:<12} {c}")
    out += [f"words          {h['words']:,}",
            f"links          {h['links']}",
            f"avg degree     {h['avg_degree']:.2f}",
            f"orphan rate    {h['orphan_rate']:.1f}%"]

    def section(title, rows, fmt):
        if rows:
            out.append("")
            out.append(f"{title} ({len(rows)}):")
            out.extend(f"  {fmt(r)}" for r in rows[:20])

    section("broken links", h["broken"], lambda r: f"{r[0]} -> [[{r[1]}]]")
    section("orphans", h["orphans"], lambda r: r)
    section(f"stubs (<{STUB_WORDS} words)", h["stubs"], lambda r: r)
    section("most linked", h["most_linked"], lambda r: f"{r[1]:>4}  {r[0]}")
    return "\n".join(out)


# --------------------------------------------------------------------------
# the one write
# --------------------------------------------------------------------------
def append_log(root, entry):
    """Append one dated line to the maintenance log. The only write in this module."""
    path = os.path.join(root, "log.md")
    fresh = not os.path.exists(path)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        if fresh:
            fh.write("# Maintenance log\n\n"
                     "One line per maintenance pass, newest last. Written by\n"
                     "`python -m kernel.vault --log \"...\"`. If a pass changed pages, the\n"
                     "git commit is the record of what; this is the record of why.\n\n")
        fh.write(f"- {stamp} — {entry}\n")
    return path


# --------------------------------------------------------------------------
# cli
# --------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="python -m kernel.vault",
        description="measure the knowledge vault and report what needs maintaining")
    ap.add_argument("path", nargs="?", default=DEFAULT_REL, help="vault folder (default: vault)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--log", metavar="TEXT", help="append a maintenance entry to log.md")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.path):
        print(f"no vault at {args.path}")
        return 1
    if args.log:
        append_log(args.path, args.log)
    print(json.dumps(analyse(args.path), indent=2) if args.json else report(args.path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
