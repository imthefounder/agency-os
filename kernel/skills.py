"""Skills: markdown playbooks the kernel loads when a task matches.

A skill is a .md file with frontmatter:
    ---
    name: investment-memo
    description: How this workplace writes an IC memo.
    triggers: [memo, ic, investment, deal]
    ---
    steps...
"""
from __future__ import annotations

import pathlib
import re

from . import frontmatter


class Skill(object):
    def __init__(self, data, body, path):
        self.data = data
        self.body = body
        self.path = path

    @property
    def name(self):
        return str(self.data.get("name") or self.path.stem)

    @property
    def description(self):
        return str(self.data.get("description") or "")

    @property
    def triggers(self):
        val = self.data.get("triggers") or []
        if isinstance(val, str):
            val = [v.strip() for v in val.split(",")]
        return [str(v).lower() for v in val]

    def matches(self, text):
        low = " " + (text or "").lower() + " "
        hits = [t for t in self.triggers if t and t in low]
        return hits


class SkillLibrary(object):
    def __init__(self, directory):
        self.directory = pathlib.Path(directory)
        self.skills = []
        self.load()

    def load(self):
        self.skills = []
        if not self.directory.exists():
            return self
        for path in sorted(self.directory.rglob("*.md")):
            if path.name.lower().startswith("readme"):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            meta, body = frontmatter.split_frontmatter(text)
            if not meta:
                meta = {"name": path.stem, "description": body[:120]}
            self.skills.append(Skill(meta, body, path))
        return self

    def matching(self, task, limit=2):
        scored = []
        for skill in self.skills:
            hits = skill.matches(task)
            if hits:
                scored.append((len(hits), skill, hits))
        scored.sort(key=lambda row: (-row[0], row[1].name))
        return [(s, hits) for _, s, hits in scored[:limit]]

    def get(self, name):
        key = str(name).lower()
        for skill in self.skills:
            if skill.name.lower() == key:
                return skill
        return None

    def block(self, task, limit=2):
        picks = self.matching(task, limit=limit)
        if not picks:
            return ""
        parts = ["# PLAYBOOKS THAT APPLY TO THIS TASK"]
        for skill, hits in picks:
            parts.append("## %s\n%s" % (skill.name, skill.body.strip()))
        return "\n\n".join(parts)

    def summary(self):
        return [{"name": s.name, "description": s.description,
                 "triggers": s.triggers} for s in self.skills]
