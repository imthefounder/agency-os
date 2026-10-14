#!/usr/bin/env python
"""Import Garry Tan's gstack into this workplace.

gstack (github.com/garrytan/gstack, MIT licence) is twenty-three specialists
and eight power tools, all Markdown slash commands. Two things come across:

  * The specialists - the CEO who rethinks the product, the engineering manager
    who locks the architecture, the reviewer who finds production bugs, the QA
    lead who drives a real browser, the security officer who runs the OWASP and
    STRIDE passes, the release engineer who ships the PR, the designer who
    catches AI slop, the benchmarker, the incident investigator - become agents
    on this roster, in the engineering sector. Their tools are wired to the
    parts of the kernel that make them real rather than decorative: the QA lead
    gets web.browse, the reviewer gets fs.read.
  * Every gstack skill becomes a playbook at skills/gstack-<name>.md, so an
    agent loads the procedure instead of paraphrasing it from memory.

Usage:
    python import_gstack.py                    # import from the default clone
    python import_gstack.py --source PATH      # a different gstack checkout
    python import_gstack.py --dry-run          # say what would change

Idempotent: a second run rewrites the same files and never duplicates a name.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

DEFAULT_SOURCE = pathlib.Path.home() / "Documents" / "repo_intelligence" / "gstack"
HERE = pathlib.Path(__file__).resolve().parent
PROVENANCE = "imported from gstack (github.com/garrytan/gstack, MIT)"

# The specialists worth a seat on the roster, and the tools that make each one
# more than a job title. Playbook names point at the gstack skills that carry
# the actual procedure.
ROLES = [
    ("gstack-office-hours", "\U0001F550", "strategist",
     "Runs the office-hours rethink before anything gets built: what is this, "
     "who is it for, why would they care, and what would have to be true for it "
     "to matter. Gstack's first move, and the one that stops expensive work.",
     ["fs.read", "fs.list", "memory.search", "memory.remember", "web.search"],
     "office-hours, plan-ceo-review", "fund", "tactical", ["chief-of-staff"]),
    ("gstack-eng-manager", "\U0001F3D7", "engineer",
     "Locks the architecture before code is written and refuses to let a plan "
     "drift. Reads the tree, writes the interface, names the trade-off, and says "
     "what it will not build. The engineering manager from gstack's /plan-eng-review.",
     ["fs.read", "fs.write", "fs.list", "files.find", "memory.search"],
     "plan-eng-review, autoplan", "engineering", "tactical", ["chief-of-staff"]),
    ("gstack-code-reviewer", "\U0001F50D", "reviewer",
     "Reviews a change like it is going to production tonight: correctness, "
     "edge cases, security, the bug the author did not see. Reports findings "
     "with file and line, never vibes. Gstack's /review.",
     ["fs.read", "fs.list", "files.find", "memory.search", "web.search"],
     "review, codex", "engineering", "tactical", ["gstack-eng-manager"]),
    ("gstack-qa-lead", "\U0001F9EA", "verifier",
     "Drives a real browser against a real URL, walks the flows, and reports "
     "what actually broke - with the evidence. Uses the headless browser built "
     "into this workplace, so it does not need a paid key to look at a page.",
     ["web.browse", "web.search", "http.get", "fs.read", "fs.write", "files.find"],
     "qa, qa-only", "engineering", "tactical", ["chief-of-staff"]),
    ("gstack-security-officer", "\U0001F6E1", "auditor",
     "Runs the OWASP and STRIDE pass over a change or a service: what is "
     "exposed, what is trusted that should not be, what leaks a secret. Writes "
     "findings only, never touches the code. Gstack's /cso.",
     ["fs.read", "fs.list", "files.find", "web.search", "memory.search"],
     "cso, careful, guard", "engineering", "tactical", ["chief-of-staff"]),
    ("gstack-release-engineer", "\U0001F680", "operator",
     "Takes a reviewed change and ships it: pre-flight checks, the commit, the "
     "push, the deploy, then verification that what is live is what was built. "
     "Gstack's /ship and /land-and-deploy, minus the ceremony.",
     ["fs.read", "fs.write", "fs.list", "shell.run", "http.get", "memory.search"],
     "ship, land-and-deploy, canary", "engineering", "tactical", ["chief-of-staff"]),
    ("gstack-design-reviewer", "\U0001F3A8", "designer",
     "Reviews an interface for the things that make software look generated: "
     "inconsistent spacing, default type, no hierarchy, decoration instead of "
     "structure. Catches AI slop before a user does. Gstack's /design-review.",
     ["fs.read", "fs.list", "web.browse", "memory.search"],
     "design-review, design-consultation, design-shotgun", "design",
     "tactical", ["chief-of-staff"]),
    ("gstack-benchmarker", "\U0001F4C8", "analyst",
     "Measures instead of guessing: writes the benchmark, runs it again after "
     "the change, and reports the delta with the command that produced it. "
     "Gstack's /benchmark.",
     ["fs.read", "fs.write", "files.find", "shell.run", "csv.summary"],
     "benchmark, benchmark-models", "engineering", "tactical",
     ["gstack-eng-manager"]),
    ("gstack-investigator", "\U0001F52C", "investigator",
     "Starts from the symptom and works backwards to the cause: reproduce, "
     "isolate, prove, then fix. Refuses to guess, and says so when the cause "
     "is still unknown. Gstack's /investigate.",
     ["fs.read", "fs.list", "files.find", "memory.search", "web.search", "http.get"],
     "investigate, health, retro", "engineering", "tactical", ["chief-of-staff"]),
]

PLAYBOOK_NOTE = (
    "\n\n---\n\n_Procedure imported from gstack (%s). Load it, follow the "
    "steps, and keep the output format it asks for._\n" % PROVENANCE)


def parse_frontmatter(text):
    """name/description from a leading --- block, without a yaml dependency."""
    meta = {}
    body = text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            head = text[3:end]
            body = text[end + 4:]
            for line in head.splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    key = key.strip()
                    if key in ("name", "description"):
                        meta[key] = value.strip().strip('"').strip("'")
    return meta, body.strip()


def write_playbooks(source, skills_dir, dry, log):
    made = 0
    for folder in sorted(p for p in source.iterdir() if p.is_dir()):
        skill_file = folder / "SKILL.md"
        if not skill_file.exists():
            continue
        try:
            text = skill_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        meta, body = parse_frontmatter(text)
        name = "gstack-%s" % (meta.get("name") or folder.name)
        description = meta.get("description") or ("gstack procedure: %s" % folder.name)
        triggers = [w for w in re.split(r"[^a-z0-9]+", folder.name.lower()) if w]
        body = body[:14000] + PLAYBOOK_NOTE
        target = skills_dir / ("%s.md" % name)
        front = [
            "---",
            "name: %s" % name,
            'description: "%s"' % description.replace('"', "'")[:400],
            "triggers: [%s]" % ", ".join(triggers[:6]),
            "imported_from: gstack/%s" % folder.name,
            "provenance: %s" % PROVENANCE,
            "license: MIT",
            "---",
            "",
        ]
        log("playbook %-34s <- %s" % (name, folder.name))
        if not dry:
            target.write_text("\n".join(front) + body + "\n", encoding="utf-8")
        made += 1
    return made


def write_agents(source, agents_dir, dry, log):
    made = 0
    for slug, emoji, role, mission, tools, playbooks, sector, tier, escalates in ROLES:
        loaded = ", ".join("skills/gstack-%s.md" % p.strip()
                           for p in playbooks.split(",") if p.strip())
        body = "\n\n".join([
            "You are %s, imported into this workplace from gstack." % slug.replace("-", " "),
            mission,
            "Load the playbook(s) that carry the procedure before you start: %s. "
            "Follow their steps and their output format - do not improvise a "
            "process where a written one exists." % loaded,
            "Work from evidence. Every claim gets the file, the line, the URL or "
            "the command output that supports it. If you could not verify "
            "something, say that plainly instead of filling the gap.",
            "Return: findings first, then what you changed or recommend, then "
            "ASSUMPTIONS - the things you took as given that were not stated.",
        ])
        front = [
            "---",
            "name: %s" % slug,
            "emoji: %s" % emoji,
            "role: %s" % role,
            "tier: %s" % tier,
            "sector: %s" % sector,
            "topics: [%s]" % ", ".join(re.split(r"[^a-z0-9]+", slug.replace("gstack-", ""))),
            "tools: [%s]" % ", ".join(tools),
            "escalates_to: %s" % escalates[0],
            "model_tier: standard",
            "imported_from: gstack",
            "provenance: %s" % PROVENANCE,
            "kpis: [every finding traceable to evidence, no unresolved assumption left unstated]",
            "---",
            "",
        ]
        target = agents_dir / ("%s.md" % slug)
        log("agent    %-34s tools=%d" % (slug, len(tools)))
        if not dry:
            target.write_text("\n".join(front) + body + "\n", encoding="utf-8")
        made += 1
    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description="Import gstack specialists and playbooks.")
    ap.add_argument("--source", default=str(DEFAULT_SOURCE), help="a gstack checkout")
    ap.add_argument("--root", default=str(HERE), help="this workplace")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    source = pathlib.Path(args.source)
    if not (source / "README.md").exists():
        print("no gstack checkout at %s - pass --source PATH" % source)
        return 2
    root = pathlib.Path(args.root)
    skills_dir = root / "skills"
    agents_dir = root / "agents"
    if not skills_dir.exists() or not agents_dir.exists():
        print("%s does not look like a workplace (no skills/ or agents/)" % root)
        return 2

    lines = []

    def log(text):
        lines.append(text)

    print("source: %s" % source)
    print("dry run" if args.dry_run else "writing into %s" % root)
    playbooks = write_playbooks(source, skills_dir, args.dry_run, log)
    agents = write_agents(source, agents_dir, args.dry_run, log)
    for line in lines:
        print("  " + line)
    print("\n%d playbooks, %d specialists%s" % (
        playbooks, agents, " (nothing written)" if args.dry_run else ""))
    if not args.dry_run:
        print("next: python megha.py doctor   (to confirm the roster accepted them)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
