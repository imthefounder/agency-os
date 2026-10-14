"""Task -> agent routing. Deterministic, explainable, and it learns from history."""
from __future__ import annotations

import json
import pathlib
import re

VERB_HINTS = {
    "draft": ["writer", "memo", "brand", "brief"],
    "write": ["writer", "brand", "memo", "ghost"],
    "research": ["research", "scout", "analyst"],
    "find": ["scout", "research"],
    "summarize": ["research", "brief", "analyst"],
    "summarise": ["research", "brief", "analyst"],
    "analyze": ["analyst", "diligence", "data"],
    "analyse": ["analyst", "diligence", "data"],
    "review": ["critic", "review", "editor"],
    "check": ["critic", "review"],
    "audit": ["critic", "review"],
    "memo": ["memo"],
    "memo": ["memo"],
    "diligence": ["diligence"],
    "term sheet": ["terms"],
    "cap table": ["terms"],
    "model": ["data", "analyst"],
    "forecast": ["data", "analyst"],
    "note": ["editor", "writer"],
    "edit": ["editor", "writer"],
    "proofread": ["editor"],
    "monday": ["chief-of-staff", "briefing"],
    "week": ["chief-of-staff", "briefing"],
    "today": ["chief-of-staff", "inbox"],
    "priorities": ["chief-of-staff"],
    "brief": ["chief-of-staff", "briefing"],
    "briefing": ["briefing", "chief-of-staff"],
    "data": ["data-analyst"],
    "csv": ["data-analyst"],
    "spreadsheet": ["data-analyst"],
    "calculate": ["data-analyst"],
    "forecast": ["data-analyst"],
    "summarize this": ["data-analyst", "researcher"],
    "plan": ["chief-of-staff", "calendar"],
    "schedule": ["calendar"],
    "trip": ["travel"],
    "travel": ["travel"],
    "board": ["board"],
    "lp": ["lp"],
    "investor": ["lp", "fund-ops"],
    "portfolio": ["portfolio"],
    "founder": ["founder"],
    "hbcU".lower(): ["hbcu"],
    "summit": ["summit"],
    "event": ["summit"],
    "keynote": ["keynote"],
    "talk": ["keynote"],
    "tweet": ["social"],
    "post": ["social", "brand"],
    "linkedin": ["social", "brand"],
    "instagram": ["social"],
    "newsletter": ["brand", "social"],
    "script": ["automation"],
    "scrape": ["automation", "research"],
    "automate": ["automation"],
    "remember": ["memory"],
    "recall": ["memory"],
    "who is": ["research", "people"],
    "intro": ["people"],
    "network": ["people"],
    "connect": ["people"],
    "hire": ["chief-of-staff"],
    "roster": ["chief-of-staff"],
}


class Router(object):
    def __init__(self, roster, memory=None, journal_dir=None):
        self.roster = roster
        self.memory = memory
        self.journal_dir = pathlib.Path(journal_dir) if journal_dir else None
        self._history = None

    # --- history ----------------------------------------------------
    def history(self):
        """Agent -> (runs, approvals) learned from past transcripts."""
        if self._history is not None:
            return self._history
        hist = {}
        if self.journal_dir and self.journal_dir.exists():
            for meta in sorted(self.journal_dir.glob("*/meta.json")):
                try:
                    data = json.loads(meta.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                for agent in data.get("agents_used") or []:
                    runs, ok = hist.get(agent, (0, 0))
                    hist[agent] = (runs + 1, ok + (1 if data.get("status") == "ok" else 0))
        self._history = hist
        return hist

    # --- scoring ----------------------------------------------------
    def score(self, task, agent):
        text = " " + (task or "").lower() + " "
        score, reasons = 0.0, []
        name = agent.name.lower()

        if "@" + name in text:
            score += 100
            reasons.append("explicitly addressed")
        if name.replace("-", " ") in text:
            score += 30
            reasons.append("named in the task")

        for topic in agent.topics:
            hits = len(re.findall(r"\b%s\b" % re.escape(topic), text))
            if hits:
                score += min(8, 4 * hits)
        if any(t in text for t in agent.topics):
            reasons.append("topic match: %s" % ", ".join(
                t for t in agent.topics if re.search(r"\b%s\b" % re.escape(t), text)))

        role_words = [w for w in re.findall(r"[a-z]+", agent.role) if len(w) > 3]
        if any(re.search(r"\b%s" % re.escape(w), text) for w in role_words):
            score += 12
            reasons.append("role wording match")

        for verb, hints in VERB_HINTS.items():
            if verb in text and any(h in name or h in agent.role.lower() for h in hints):
                score += 9
                reasons.append("verb hint: %s" % verb)

        if agent.tier == "strategic" and any(
                w in text for w in ("plan", "strategy", "decide", "priorit",
                                    "everything", "team", "agency")):
            score += 6
            reasons.append("strategic task")

        hist = self.history().get(agent.name)
        if hist and hist[0]:
            runs, ok = hist
            score += 3.0 * (ok / float(runs))
            reasons.append("past runs: %d (%d ok)" % (runs, ok))
        return score, reasons

    def rank(self, task, limit=None):
        rows = []
        for agent in self.roster.agents:
            score, reasons = self.score(task, agent)
            rows.append((score, agent, reasons))
        rows.sort(key=lambda r: (-r[0], r[1].name))
        return rows if limit is None else rows[:limit]

    def route(self, task, min_score=4.0):
        """Return (agent, score, reasons) or (None, 0, []) when nothing fits."""
        best = None
        for score, agent, reasons in self.rank(task):
            if score >= min_score:
                best = (agent, score, reasons)
                break
        if best is None:
            fallback = self.roster.get("chief-of-staff") or (
                self.roster.agents[0] if self.roster.agents else None)
            return (fallback, 0.0, ["no specialist matched — defaulted"]) if fallback \
                else (None, 0.0, [])
        return best

    def team(self, task, size=3, floor=3.0):
        """Best N distinct agents. `floor` is the "stop when it gets weak" line;
        a swarm passes a low floor because it wants breadth, not just top picks."""
        picked, seen = [], set()
        for score, agent, reasons in self.rank(task):
            if floor and score < floor and picked:
                break
            if agent.name in seen:
                continue
            seen.add(agent.name)
            picked.append((agent, score, reasons))
            if len(picked) >= size:
                break
        return picked
