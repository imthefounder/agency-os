"""`agency.py init` — the interview that makes this workplace hers.

Eight questions, two minutes. Answers are written to plain markdown she owns, so
she can edit them by hand later without touching any code. The same questions
are asked by the dashboard's welcome wizard, from this one list.
"""
from __future__ import annotations

import json
import pathlib
import shutil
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
    ("hopes", "What do you want this workplace to take off your plate?",
     "The repeat work: first-pass diligence notes, intros that need a warm "
     "paragraph, keeping the portfolio map current, and turning talks and "
     "interviews into writing in my own voice."),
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
    "hopes": "What this workplace should take off her plate",
    "corrections": "Corrections — what to stop doing",
}


#: What to type, when there is no sample answer to fall back on. A fresh
#: interview shows these instead of somebody else's words.
HINTS = {
    "self": "e.g. Your Name — founder, one line on what you do and for whom.",
    "world": "e.g. your city, your industry, your customers, the names everyone here should know.",
    "voice": "e.g. plain and direct, short sentences, no corporate filler.",
    "goals": "e.g. what must be true by the end of this quarter, three lines.",
    "network": "e.g. the people, companies and groups that show up in most of your work.",
    "rules": "e.g. never invent a fact; never send anything without my approval.",
    "hopes": "e.g. the report I write every month, the follow-ups I never get to.",
    "corrections": "optional — press enter to skip",
}

#: The folder ships with a sample profile so the first demo is not blank. Every
#: agent call carries that profile, so until it is replaced every answer is
#: about somebody else's job. These two markers keep that state honest on disk.
SAMPLE_MARKER = ".sample.json"
OWNER_MARKER = ".owner.json"

#: Everything that belongs to the sample profile, and to nobody else.
SAMPLE_FILES = ("self.md", "world.md", "voice.md", "goals.md", "network.md",
                "rules.md", "corrections.md", "hopes.md", "facts.jsonl")


def is_sample_profile(root):
    """True while the shipped sample profile is still in the folder."""
    return (pathlib.Path(root) / "profile" / SAMPLE_MARKER).exists()


def is_claimed(root):
    """True once somebody has replaced the sample with their own answers."""
    return (pathlib.Path(root) / "profile" / OWNER_MARKER).exists()


def needs_claim(root):
    """True while the sample profile is still unclaimed - the launchers' question."""
    return is_sample_profile(root) and not is_claimed(root)


def _archive_shipped_profile(root, profile):
    """Move the sample profile aside so a person's own answers can take its place.

    Nothing is deleted: every sample file moves to archive/profile-shipped-<stamp>/
    and stays readable there. Returns that folder, or "" if there was nothing to move.
    """
    dest = pathlib.Path(root) / "archive" / ("profile-shipped-%s" % time.strftime("%Y%m%d-%H%M%S"))
    names = list(SAMPLE_FILES) + ["%s.local.md" % key for key in TITLES]
    moved = 0
    for name in names:
        path = profile / name
        if not path.exists():
            continue
        dest.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(dest / name))
        moved += 1
    return str(dest) if moved else ""


def _doc(key, answer, stamp):
    """The shape of every profile file. One place, so the wizard and `init`
    cannot drift into writing two different formats."""
    return "\n".join(["# %s" % TITLES.get(key, key.title()), "",
                      "_Set up %s by `agency.py init`. Edit this file any time — "
                      "every agent reads it._" % stamp, "", answer, ""])


def _read_answer(profile, key):
    """What the profile says right now, and which file said it.

    A hand-edited or wizard-written `.local.md` wins over the file that shipped,
    because that is the one the person touched last.
    """
    for name in ("%s.local.md" % key, "%s.md" % key):
        path = profile / name
        if not path.exists():
            continue
        body, started = [], False
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("_Set up"):
                started = True
                continue
            if started:
                body.append(line)
            elif line.startswith("#") or not line.strip():
                continue
            else:
                started = True
                body.append(line)
        text = "\n".join(body).strip()
        if text:
            return text, name
    return "", ""


def _append_facts(facts_path, facts, stamp):
    """Add facts that are not already on file. Returns how many were added."""
    existing = set()
    if facts_path.exists():
        for line in facts_path.read_text(encoding="utf-8").splitlines():
            try:
                existing.add(json.loads(line).get("fact", "").strip().lower())
            except ValueError:
                continue
    rows = []
    for fact in facts:
        if fact.strip().lower() in existing:
            continue
        rows.append(json.dumps({"ts": stamp, "fact": fact,
                                "source": "onboarding interview",
                                "tags": ["onboarding", fact.split(":", 1)[0]],
                                "agent": None}, ensure_ascii=False))
    if rows:
        with facts_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(rows) + "\n")
    return len(rows)


def _ask(question, default, interactive=True, answers=None, key=None, hint=""):
    if answers and key and answers.get(key):
        return answers[key]
    if not interactive:
        return default
    print("\n" + question)
    if hint:
        # A fresh interview has no sample answer to fall back on: pressing enter
        # would quietly import somebody else's words, so show what to type and
        # let a blank line mean "skip this one".
        print("  %s" % hint)
    else:
        print("  [enter] to accept: %s" % default)
    try:
        reply = input("  > ").strip()
    except (EOFError, KeyboardInterrupt):
        reply = ""
    return reply or default


def run_init(root, interactive=True, answers=None, force=False, fresh=False):
    root = pathlib.Path(root)
    profile = root / "profile"
    profile.mkdir(parents=True, exist_ok=True)
    archived = ""
    collected = {}
    for key, question, default in QUESTIONS:
        if fresh:
            collected[key] = _ask(question, "", interactive=interactive,
                                  answers=answers, key=key,
                                  hint=HINTS.get(key, ""))
        else:
            collected[key] = _ask(question, default, interactive=interactive,
                                  answers=answers, key=key)

    if fresh and not any((collected.get(key) or "").strip() for key in collected):
        # Every question was skipped. Archiving the sample now would leave a
        # workplace that knows nothing, and the person would think it broke.
        # Nothing changes; the next start asks again.
        return {"profile_files": [], "facts_added": 0,
                "questions": len(QUESTIONS), "archived": "", "skipped_all": True}
    if fresh:
        # The answers have to belong to the person, not sit beside the sample:
        # memory injects every profile/*.md, so a sample left in place keeps
        # steering every answer. Move it to archive/ (never delete) first.
        archived = _archive_shipped_profile(root, profile)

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
        path.write_text(_doc(key, answer, stamp), encoding="utf-8", newline="\n")
        written.append(str(path))
        facts.append("%s: %s" % (key, answer.replace("\n", " ")))

    facts_path = profile / "facts.jsonl"
    added = _append_facts(facts_path, facts, stamp)
    written.append(str(facts_path))
    if fresh:
        # The person has replaced the sample: say so on disk, so a launcher
        # never asks again and the dashboard wizard knows the interview happened.
        skipped = [key for key in collected if not collected.get(key)]
        owner = profile / OWNER_MARKER
        owner.write_text(json.dumps(
            {"claimed_at": stamp, "fresh": True,
             "answered": [key for key in collected if collected.get(key)],
             "skipped": skipped, "replaced_sample_at": archived,
             "questions": len(QUESTIONS)}, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8", newline="\n")
        written.append(str(owner))
        mark_setup_complete(root, skipped=skipped, stamp=stamp)
    return {"profile_files": written, "facts_added": added,
            "questions": len(QUESTIONS), "archived": archived}


# ---------------------------------------------------------------- the wizard

#: Written when the welcome wizard is finished or deliberately skipped. Its only
#: job is to stop the dashboard offering the interview again, so a marker that
#: cannot be read is treated as "not finished yet" rather than crashing.
SETUP_MARKER = ".setup.json"


def questions_with_answers(root):
    """The interview as the dashboard shows it: what each file says right now.

    The shipped answers are pre-filled, because this workplace was built around
    a real person and a blank form would throw that away. `answer` is what she
    would keep if she changed nothing, `source` is the file it came from, and
    `edited` says whether it is already hers rather than the file that shipped.
    """
    profile = pathlib.Path(root) / "profile"
    rows = []
    for key, question, default in QUESTIONS:
        current, source = _read_answer(profile, key)
        rows.append({"key": key, "question": question, "default": default,
                     "answer": current or default, "source": source,
                     "edited": source.endswith(".local.md")})
    return rows


def save_answers(root, answers, stamp=None):
    """Keep the answers that changed. Nothing else is touched.

    A changed answer is written as `<key>.local.md`, never over the file that
    shipped: the original stays readable and `memory` layers the new one on top.
    An answer that matches what is already on file writes nothing at all, so
    clicking through the wizard without changing anything leaves no residue.
    """
    root = pathlib.Path(root)
    profile = root / "profile"
    profile.mkdir(parents=True, exist_ok=True)
    stamp = stamp or time.strftime("%Y-%m-%d %H:%M:%S")
    known = {key: default for key, _question, default in QUESTIONS}
    refused = sorted(k for k in (answers or {}) if k not in known)
    if refused:
        # Nothing is written when anything is wrong: a refused payload must not
        # leave the valid half on disk behind it.
        return {"written": [], "unchanged": [], "refused": refused,
                "facts_added": 0}
    written, unchanged, facts = [], [], []
    for key, default in known.items():
        if key not in (answers or {}):
            continue
        answer = str(answers.get(key) or "").strip()
        if not answer:
            continue
        current, _source = _read_answer(profile, key)
        if answer == current or (not current and answer == default):
            unchanged.append("%s.md" % key)
            continue
        path = profile / ("%s.local.md" % key)
        path.write_text(_doc(key, answer, stamp), encoding="utf-8", newline="\n")
        written.append(path.name)
        facts.append("%s: %s" % (key, answer.replace("\n", " ")))
    added = _append_facts(profile / "facts.jsonl", facts, stamp) if facts else 0
    return {"written": written, "unchanged": unchanged, "refused": refused,
            "facts_added": added}


def mark_setup_complete(root, skipped=None, stamp=None):
    """Close the wizard: write the marker that stops it appearing on load."""
    root = pathlib.Path(root)
    profile = root / "profile"
    profile.mkdir(parents=True, exist_ok=True)
    stamp = stamp or time.strftime("%Y-%m-%d %H:%M:%S")
    path = profile / SETUP_MARKER
    path.write_text(json.dumps({"completed_at": stamp,
                                "skipped": sorted(skipped or []),
                                "questions": len(QUESTIONS)},
                               indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8", newline="\n")
    return {"marker": str(path), "completed_at": stamp}


def setup_state(root):
    """Everything the wizard needs to decide what to show, and in what order."""
    root = pathlib.Path(root)
    profile = root / "profile"
    marker = profile / SETUP_MARKER
    completed, completed_at = False, ""
    if marker.exists():
        try:
            completed_at = json.loads(marker.read_text(encoding="utf-8")).get("completed_at", "")
            completed = True
        except ValueError:
            # An unreadable marker offers the wizard again rather than hiding it
            # behind a corrupt file: better a form she can skip than a silence.
            completed = False
    files = sorted(p.name for p in profile.glob("*.md") if not p.name.startswith("README"))
    return {"completed": completed, "completed_at": completed_at,
            "questions": questions_with_answers(root), "profile_files": files,
            "profile_dir": str(profile)}
