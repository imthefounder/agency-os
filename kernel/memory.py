"""Memory: the part that makes the workplace know her.

Layers, all plain files so she can read and edit every one of them:
  profile/*.md          -> durable context (who / world / voice / goals / network)
  profile/facts.jsonl   -> append-only atomic facts, each with a source
  memory/agents/*.jsonl -> what each agent learned while working
  journal/runs/<id>/    -> full transcripts of every run
"""
from __future__ import annotations

import json
import math
import pathlib
import threading
import re
import time

STOPWORDS = set("""a an and are as at be by for from has have how i if in into is it its
me my of on or that the their there these this to was were what when where which who why
will with you your do does not no yes can could should would about after before over new
make made let lets get got need needs want wants please help""".split())

PROFILE_ORDER = ["self", "world", "voice", "goals", "network", "rules", "corrections"]


def _tokens(text):
    return [t for t in re.findall(r"[a-z0-9][a-z0-9\-']+", (text or "").lower())
            if t not in STOPWORDS and len(t) > 2]


# Facts and notes are appended from several threads.
_LOCK = threading.RLock()


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


class Memory(object):
    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.profile_dir = self.root / "profile"
        self.agent_dir = self.root / "memory" / "agents"
        self.facts_file = self.profile_dir / "facts.jsonl"
        self.corrections_file = self.profile_dir / "corrections.md"

    # --- profile ----------------------------------------------------
    def profile_files(self):
        if not self.profile_dir.exists():
            return []
        docs = [p for p in sorted(self.profile_dir.glob("*.md"))]
        # A `<key>.local.md` is the owner's answer to the same question as the
        # shipped `<key>.md`. Reading both would give the sample an equal vote
        # in every prompt, so the shipped twin steps aside once a local one exists.
        local = set(p.stem[:-6] for p in docs if p.stem.endswith(".local"))
        docs = [p for p in docs if p.stem not in local]
        def rank(path):
            stem = path.stem.lower()
            for idx, key in enumerate(PROFILE_ORDER):
                if key in stem:
                    return idx
            return len(PROFILE_ORDER)
        return sorted(docs, key=lambda p: (rank(p), p.name))

    def profile_text(self, name):
        path = self.profile_dir / name
        if path.exists():
            try:
                return path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                return ""
        return ""

    def profile_docs(self):
        return [(p.stem, self.profile_text(p.name)) for p in self.profile_files()]

    # --- facts ------------------------------------------------------
    def facts(self):
        out = []
        if not self.facts_file.exists():
            return out
        for line in self.facts_file.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and row.get("fact"):
                out.append(row)
        return out

    def remember(self, fact, source="agent", tags=None, agent=None):
        fact = (fact or "").strip()
        if not fact:
            raise ValueError("empty fact")
        with _LOCK:                    # check-then-append must be atomic
            for row in self.facts():
                if row.get("fact", "").strip().lower() == fact.lower():
                    return row  # idempotent: never duplicate the same fact
            self.profile_dir.mkdir(parents=True, exist_ok=True)
            row = {"ts": _now(), "fact": fact, "source": source,
                   "tags": list(tags or []), "agent": agent}
            with self.facts_file.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    def correct(self, correction, about="", source="she"):
        """Record a correction she made. Corrections always outrank old facts."""
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        block = "- **%s** — %s%s\n" % (
            _now(), correction.strip(),
            (" (about: %s)" % about.strip()) if about else "",
        )
        with self.corrections_file.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(block)
        self.remember("CORRECTION: " + correction.strip(), source=source,
                      tags=["correction"])
        return block

    def search(self, query, limit=8):
        """Facts relevant to the query, ranked by how much the query's RARE
        words matter.

        Scoring by raw overlap meant a word that appears in thirty facts was
        worth as much as a word that appears in two, so asking about one company
        returned the fund's own profile and buried the company. Weight each
        matching word by how uncommon it is across the store instead.
        """
        qtokens = set(_tokens(query))
        rows = self.facts()
        if not qtokens:
            return []
        doc_freq, tokenised = {}, []
        for row in rows:
            toks = set(_tokens(row.get("fact", "")))
            tokenised.append(toks)
            for tok in toks:
                doc_freq[tok] = doc_freq.get(tok, 0) + 1
        total = max(len(rows), 1)
        scored = []
        for row, ftokens in zip(rows, tokenised):
            hits = qtokens & ftokens
            if not hits:
                continue
            score = sum(math.log(1.0 + total / doc_freq[tok]) for tok in hits)
            corrected = "correction" in (row.get("tags") or [])
            scored.append((score, corrected, row))
        # A correction is the newest word on its subject, so when one matches the
        # query it leads - otherwise the fact it corrects can outrank it just by
        # sharing more words ("co-invests" is not the token "invests"), and the
        # caller reads the superseded version first.
        scored.sort(key=lambda item: (not item[1], -item[0]))
        out = [row for _, _, row in scored[:limit]]
        if not out and qtokens:
            seen = set()
            for doc, text in self.profile_docs():
                if qtokens & set(_tokens(text)):
                    seen.add(doc)
            out = [{"fact": "profile section relevant to query: %s" % d,
                    "source": "profile", "tags": ["profile"]} for d in sorted(seen)]
        return out

    # --- per-agent memory ------------------------------------------
    def agent_notes(self, agent, limit=6):
        path = self.agent_dir / ("%s.jsonl" % agent)
        if not path.exists():
            return []
        rows = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
        return rows[-limit:]

    def note(self, agent, text, kind="learning"):
        self.agent_dir.mkdir(parents=True, exist_ok=True)
        path = self.agent_dir / ("%s.jsonl" % agent)
        row = {"ts": _now(), "agent": agent, "kind": kind, "note": text.strip()}
        with _LOCK:
            with path.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    # --- context assembly ------------------------------------------
    def build_context(self, agent=None, task="", budget_chars=6000, facts_limit=10):
        """Return the memory block injected ahead of every prompt."""
        parts = []
        used = 0
        header = "# WHAT YOU ALREADY KNOW (persistent memory)"
        parts.append(header)
        used += len(header)

        for name, text in self.profile_docs():
            if not text.strip():
                continue
            section = "\n## profile/%s.md\n%s" % (name, text.strip())
            if used + len(section) > budget_chars:
                trim = budget_chars - used - 40
                if trim > 400:
                    parts.append(section[:trim] + "\n[...truncated...]")
                    used += trim
                break
            parts.append(section)
            used += len(section)

        facts = self.search(task, limit=facts_limit) if task else self.facts()[-facts_limit:]
        if facts:
            lines = ["\n## facts (authoritative, sourced)"]
            for row in facts:
                src = row.get("source") or "unknown"
                lines.append("- %s  _(%s)_" % (row.get("fact", "").strip(), src))
            block = "\n".join(lines)
            parts.append(block)
            used += len(block)

        # Point at the vault. Agents used to answer "there is nothing on file"
        # while the material sat in vault/notes/ unreachable, because nothing
        # ever told them the vault existed. Naming the pages costs one line.
        pages_dir = self.root / "vault" / "notes"
        if pages_dir.is_dir():
            pages = sorted(x.stem for x in pages_dir.glob("*.md"))
            block = ("\n## the workplace vault (read a page with fs.read before "
                     "saying you have no information)\nvault/notes/: %s"
                     % ", ".join(pages))
            parts.append(block)
            used += len(block)

        if agent:
            notes = self.agent_notes(agent)
            if notes:
                lines = ["\n## your own notes from previous runs"]
                for row in notes:
                    lines.append("- [%s] %s" % (row.get("kind", "note"),
                                                row.get("note", "").strip()))
                block = "\n".join(lines)
                parts.append(block)
                used += len(block)

        if not facts and not self.profile_docs():
            parts.append("\n(no profile yet — run `python3 agency.py init` so the "
                         "workplace learns who it works for)")
        return "\n".join(parts)

    def stats(self):
        docs = self.profile_docs()
        return {
            "profile_files": len(docs),
            "profile_chars": sum(len(t) for _, t in docs),
            "facts": len(self.facts()),
            "corrections": sum(1 for row in self.facts()
                               if "correction" in (row.get("tags") or [])),
            "agents_with_notes": len(list(self.agent_dir.glob("*.jsonl")))
            if self.agent_dir.exists() else 0,
        }
