"""`agency.py init` — the interview that makes this workplace hers.

Ten questions, two minutes. Answers are written to plain markdown she owns, so
she can edit them by hand later without touching any code.
"""
from __future__ import annotations

import json
import pathlib
import time

QUESTIONS = [
    ("self", "What should the team call you, and what is your one-line role?",
     "Megan Holston-Alexander — Partner at a16z, leads the Cultural Leadership Fund (CLF)."),
    ("world", "What world should every agent already understand?",
     "Venture capital + cultural leadership: athletes, entertainers, musicians and "
     "C-level executives investing alongside a16z; Black wealth generation; the "
     "creator economy; HBCU talent pipelines."),
    ("voice", "How should writing sound coming out of here?",
     "Direct, warm, no corporate filler, no em-dash soup, no 'as an AI'. Short "
     "sentences. Confident but never salesy. Cite sources when a number appears."),
    ("goals", "What are the 3 outcomes that matter this quarter?",
     "1) CLF portfolio companies hit their next milestones.  2) Strong LP and "
     "cultural-leader engagement.  3) Her own writing and speaking stay first-rate."),
    ("network", "Who shows up in most of your work (people, orgs, companies)?",
     "a16z CLF team, CLF LPs (cultural leaders), HBCUvc, The Hidden Genius Project, "
     "All Stars Helping Kids, NBPA PLYRS UNTD, When Founder Met Funder founders."),
    ("rules", "What must the team NEVER do?",
     "Never invent a number, quote, portfolio company or person. Never send "
     "anything externally without her explicit approval. Never present public "
     "information as private knowledge."),
    ("corrections", "Anything the team gets wrong and should stop doing? "
                    "(optional — press enter to skip)",
     ""),
]

# One file per question, so she can edit any single answer without reading the
# rest. Memory ranks these by name, which is why the names matter.
TITLES = {
    "self": "Who this workplace works for",
    "world": "The world every agent already understands",
    "voice": "How writing sounds coming out of here",
    "goals": "What matters this quarter",
    "network": "The people and organisations in the loop",
    "rules": "Hard rules — the team never does these",
    "corrections": "Corrections — what to stop doing",
}


def _ask(question, default, interactive=True, answers=None, key=None):
    if answers and key and answers.get(key):
        return answers[key]
    if not interactive:
        return default
    print("\n" + question)
    print("  [enter] to accept: %s" % default)
    try:
        reply = input("  > ").strip()
    except (EOFError, KeyboardInterrupt):
        reply = ""
    return reply or default


def run_init(root, interactive=True, answers=None, force=False):
    root = pathlib.Path(root)
    profile = root / "profile"
    profile.mkdir(parents=True, exist_ok=True)
    collected = {}
    for key, question, default in QUESTIONS:
        collected[key] = _ask(question, default, interactive=interactive,
                              answers=answers, key=key)

    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    written = []
    facts = []
    for key, _question, _default in QUESTIONS:
        answer = (collected.get(key) or "").strip()
        if not answer:
            continue
        path = profile / ("%s.md" % key)
        if path.exists() and not force:
            # Never overwrite a file she owns: the interview layers a .local.md
            # on top, and memory reads both.
            path = profile / ("%s.local.md" % key)
        doc = ["# %s" % TITLES.get(key, key.title()), "",
               "_Set up %s by `agency.py init`. Edit this file any time — every "
               "agent reads it._" % stamp, "", answer, ""]
        path.write_text("\n".join(doc), encoding="utf-8", newline="\n")
        written.append(str(path))
        facts.append("%s: %s" % (key, answer.replace("\n", " ")))

    facts_path = profile / "facts.jsonl"
    existing = set()
    if facts_path.exists():
        for line in facts_path.read_text(encoding="utf-8").splitlines():
            try:
                existing.add(json.loads(line).get("fact", "").strip().lower())
            except ValueError:
                continue
    rows, added = [], 0
    for fact in facts:
        if fact.strip().lower() in existing:
            continue
        rows.append(json.dumps({"ts": stamp, "fact": fact,
                                "source": "onboarding interview",
                                "tags": ["onboarding", fact.split(":", 1)[0]],
                                "agent": None}, ensure_ascii=False))
        added += 1
    if rows:
        with facts_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(rows) + "\n")
    written.append(str(facts_path))
    return {"profile_files": written, "facts_added": added,
            "questions": len(QUESTIONS)}
