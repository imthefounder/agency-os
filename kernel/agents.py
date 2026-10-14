"""Agents-as-markdown: an agent is a file. Hire/fire/edit = file operations."""
from __future__ import annotations

import pathlib
import threading

from . import frontmatter

REQUIRED = ("name", "role", "topics", "system_prompt")

TEMPLATE = """---
name: {name}
emoji: {emoji}
role: {role}
tier: {tier}
sector: {sector}
topics: [{topics}]
tools: [memory.search, fs.read, fs.write, time.now]
escalates_to: chief-of-staff
model_tier: standard
kpis: [{kpis}]
---
{body}
"""


class Agent(object):
    def __init__(self, data, path=None):
        self.data = data or {}
        self.path = pathlib.Path(path) if path else None

    # --- accessors --------------------------------------------------
    @property
    def name(self):
        return str(self.data.get("name") or (self.path.stem if self.path else "unnamed"))

    @property
    def role(self):
        return str(self.data.get("role") or self.name.replace("-", " "))

    @property
    def emoji(self):
        return str(self.data.get("emoji") or "*")

    @property
    def tier(self):
        return str(self.data.get("tier") or "tactical")

    @property
    def sector(self):
        return str(self.data.get("sector") or "general")

    @property
    def model_tier(self):
        return str(self.data.get("model_tier") or "standard")

    @property
    def topics(self):
        val = self.data.get("topics") or []
        if isinstance(val, str):
            val = [v.strip() for v in val.split(",")]
        return [str(v).lower() for v in val]

    @property
    def tools(self):
        val = self.data.get("tools") or []
        if isinstance(val, str):
            val = [v.strip() for v in val.split(",")]
        return [str(v) for v in val]

    @property
    def kpis(self):
        val = self.data.get("kpis") or []
        if isinstance(val, str):
            val = [v.strip() for v in val.split(",")]
        return [str(v) for v in val]

    @property
    def escalates_to(self):
        return str(self.data.get("escalates_to") or "chief-of-staff")

    @property
    def body(self):
        return str(self.data.get("system_prompt") or self.data.get("_body") or "").strip()

    def system_prompt(self):
        lines = [
            "AGENT: %s (%s)" % (self.name, self.role),
            "SECTOR: %s | TIER: %s | MODEL TIER: %s" % (self.sector, self.tier,
                                                        self.model_tier),
            "",
            self.body,
            "",
            "HOUSE RULES:",
            "- You are one agent inside a workplace. Stay inside your role; if the",
            "  task belongs to someone else, say which agent should take it.",
            "- Never invent facts, numbers, quotes or citations. If you do not know,",
            "  say what you would need to check and where you would check it.",
            "- Prefer concrete output (a draft, a list, a file) over commentary.",
            "- Call out any assumption you made at the end under ASSUMPTIONS.",
        ]
        if self.kpis:
            lines += ["", "YOUR SUCCESS METRICS: " + "; ".join(self.kpis)]
        return "\n".join(lines)

    # --- validation -------------------------------------------------
    def problems(self):
        issues = []
        for key in REQUIRED:
            if not self.data.get(key):
                issues.append("missing required field: %s" % key)
        if self.body and len(self.body) < 80:
            issues.append("system prompt is very short (<80 chars)")
        returns = self.data.get("returns")
        if returns is not None and not isinstance(returns, (dict, str)):
            issues.append("returns must be text or a map")
        return issues

    def to_dict(self):
        out = dict(self.data)
        out.pop("_body", None)
        return {
            "name": self.name,
            "emoji": self.emoji,
            "role": self.role,
            "tier": self.tier,
            "sector": self.sector,
            "model_tier": self.model_tier,
            "topics": self.topics,
            "tools": self.tools,
            "kpis": self.kpis,
            "escalates_to": self.escalates_to,
            "path": str(self.path) if self.path else None,
            "extra": {k: v for k, v in out.items()
                      if k not in ("name", "emoji", "role", "tier", "sector",
                                   "model_tier", "topics", "tools", "kpis",
                                   "escalates_to", "system_prompt")},
        }


_PARSED = {}
_CACHE_LOCK = threading.RLock()


def _parse_agent_file(path):
    """Parse one agent file, memoised on (size, mtime).

    A run builds an Agency per job and the suite builds hundreds: re-reading
    171 files every time is waste. Any edit changes mtime, so nothing stale
    survives a save.
    """
    try:
        stat = path.stat()
    except OSError:
        return None
    key = (str(path), stat.st_size, stat.st_mtime_ns)
    with _CACHE_LOCK:
        if key in _PARSED:
            return _PARSED[key]
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    result = frontmatter.split_frontmatter(text)
    with _CACHE_LOCK:
        _PARSED[key] = result
    return result


class Roster(object):
    """Loads every agent file under agents/."""

    def __init__(self, directory):
        self.directory = pathlib.Path(directory)
        self.agents = []
        self.errors = []
        self.load()

    def load(self):
        self.agents, self.errors = [], []
        if not self.directory.exists():
            self.errors.append("agents directory not found: %s" % self.directory)
            return self
        for path in sorted(self.directory.rglob("*.md")):
            if path.name.lower().startswith("readme"):
                continue
            parsed = _parse_agent_file(path)
            if parsed is None:
                self.errors.append("%s: unreadable" % path)
                continue
            meta, body = parsed
            if not meta:
                self.errors.append("%s: no frontmatter block" % path.name)
                continue
            # imported documents, not people: they stay on disk and stay
            # readable, but they are not on the team and nothing is routed to them
            if str(meta.get("tier") or "").strip().lower() == "reference":
                continue
            meta["_body"] = body
            if not meta.get("system_prompt"):
                meta["system_prompt"] = body
            agent = Agent(meta, path)
            issues = agent.problems()
            if issues:
                for issue in issues:
                    self.errors.append("%s: %s" % (path.name, issue))
            self.agents.append(agent)
        return self

    # --- lookups ----------------------------------------------------
    def names(self):
        return [a.name for a in self.agents]

    def get(self, name):
        key = str(name).strip().lower().lstrip("@")
        for agent in self.agents:
            if agent.name.lower() == key:
                return agent
        for agent in self.agents:
            if key and key in agent.name.lower():
                return agent
        return None

    def sectors(self):
        out = {}
        for agent in self.agents:
            out.setdefault(agent.sector, []).append(agent.name)
        return out

    def summary(self):
        return [
            {"name": a.name, "emoji": a.emoji, "role": a.role, "sector": a.sector,
             "tier": a.tier, "topics": a.topics, "file": a.path.name if a.path else ""}
            for a in self.agents
        ]


def hire(directory, name, role="", sector="general", tier="tactical",
         emoji="*", topics=(), kpis=(), body="", overwrite=False):
    """Create a new agent file. Refuses to clobber unless asked."""
    directory = pathlib.Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    slug = str(name).strip().lower().replace(" ", "-").replace("_", "-")
    path = directory / ("%s.md" % slug)
    if path.exists() and not overwrite:
        raise FileExistsError("%s already exists" % path)
    if not body:
        body = (
            "You are %s, the %s on this team.\n\n"
            "What you own:\n"
            "- <the recurring outcome you are accountable for>\n"
            "- <the artifact you produce and where it lands>\n\n"
            "How you work:\n"
            "- Ask for the smallest missing input instead of guessing.\n"
            "- Produce the artifact, not a description of the artifact.\n"
            "- Escalate to %s when the decision is above your authority.\n"
            % (slug, role or "specialist", "chief-of-staff")
        )
    text = TEMPLATE.format(
        name=slug, emoji=emoji, role=role or slug.replace("-", " "),
        tier=tier, sector=sector, topics=", ".join(topics) or "general",
        kpis=", ".join(kpis) or "on-time delivery", body=body,
    )
    path.write_text(text, encoding="utf-8", newline="\n")
    return path
