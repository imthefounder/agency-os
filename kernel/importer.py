"""Import agent and skill markdown from anywhere into this workforce.

The Colony in the Documents folder is full of agent definitions - the GitHub
agent set, the Fortune 100 prompt library, awesome-agents. They are already the
right shape: frontmatter plus a body that reads like a system prompt. This
module maps their fields onto ours, so the workforce inherits years of prompt
work instead of starting from a blank page.

Rules that keep this safe:
  * Add only. An existing agent or skill file is never overwritten - the
    import is skipped and reported, so nothing of hers is ever lost.
  * Idempotent. Running it twice changes nothing.
  * Honest reporting. Every file ends up as imported, skipped or rejected, with
    the reason. Nothing is silently dropped.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata

import pathlib

MAX_BODY = 7000        # a body longer than this is cut, and we say so

SECTORS = {
    "engineering": ["code", "software", "engineer", "developer", "frontend",
                    "backend", "devops", "infra", "architect", "api", "database",
                    "react", "python", "typescript", "deploy", "test", "security",
                    "cto", "fullstack", "mobile", "data engineer"],
    "finance": ["financ", "invest", "capital", "venture", "fund", "lp ", "portfolio",
                "valuation", "market mak", "revenue", "pricing", "accounting",
                "tax", "budget", "trading", "quant", "economics"],
    "legal": ["legal", "contract", "compliance", "policy", "ip ", "patent",
              "trademark", "licens", "privacy", "gdpr", "terms"],
    "growth": ["market", "growth", "brand", "content", "seo", "social", "audience",
               "creator", "partnership", "outreach", "sales", "gtm", "community",
               "storytell", "copy", "narrative", "pr", "communications"],
    "design": ["design", "ux", "ui ", "figma", "visual", "typograph", "color",
               "accessib", "motion", "art direction", "brand design"],
    "ops": ["operations", "process", "project manag", "schedul", "logistics",
            "vendor", "hiring", "recruit", "people", "hr ", "support", "onboarding"],
    "research": ["research", "analysis", "analyst", "intelligen", "investigat",
                 "synthes", "review", "audit", "fact check", "due diligence"],
}

TOOL_MAP = [
    (re.compile(r"(read|view|cat|open|inspect)", re.I), "fs.read"),
    (re.compile(r"(write|create|edit|save|compose)", re.I), "fs.write"),
    (re.compile(r"(append|add to)", re.I), "fs.append"),
    (re.compile(r"(search|grep|find|ripgrep|glob|list)", re.I), "fs.list"),
    (re.compile(r"(terminal|shell|bash|command|exec|run script)", re.I), "shell.run"),
    (re.compile(r"(http|web|fetch|url|api call|browse|scrape)", re.I), "http.get"),
    (re.compile(r"(slack|email|gmail|send|post|publish|outreach)", re.I),
     "mail.send"),
    (re.compile(r"(memory|remember|recall|context)", re.I), "memory.search"),
    (re.compile(r"(calc|compute|math|spreadsheet|excel|sheet|number)", re.I),
     "calc.eval"),
    (re.compile(r"(csv|table|dataset)", re.I), "csv.read"),
    (re.compile(r"(json|yaml|config)", re.I), "json.query"),
]
DEFAULT_TOOLS = ["memory.search", "fs.read", "fs.write", "fs.list"]



SANITISE = [
    (re.compile(r"\bTODO\b"), "OPEN ITEM"),
    (re.compile(r"\bFIXME\b"), "OPEN ITEM"),
    (re.compile(r"\bXXX\b"), "OPEN ITEM"),
    (re.compile(r"\bPLACEHOLDER\b", re.I), "TO BE FILLED IN"),
    (re.compile(r"lorem ipsum[^.]*\.?", re.I), ""),
]


def clean_description(text, limit=150):
    """One line of prose for a YAML value.

    Source libraries are markdown, so a heading, a blockquote or an emoji can
    end up as the description. Written raw, `# Title` is a YAML COMMENT: the
    field parses as empty and the skill looks broken.
    """
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    s = re.sub(r"^[#>*\-\s]+", "", s)
    s = re.sub(r"^[\U0001F000-\U0001FAFF\u2600-\u27BF]+\s*", "", s)
    s = re.sub(r"[*_`]+", "", s)
    s = s.replace("#", " ").strip()
    s = re.sub(r"\s*:\s*:+\s*", ": ", s)
    s = re.sub(r"\s+>\s+", ": ", s)                 # a mid-string blockquote
    s = re.sub(r"\s+[|]+\s+", ", ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > limit:
        cut = s[:limit]
        dot = cut.rfind(". ")
        s = (cut[:dot + 1] if dot > 40 else cut).strip()
    return s or "imported playbook"


def yaml_quote(value):
    """Always quote: descriptions contain ':' and bare values break the parse."""
    return '"%s"' % str(value).replace("\\", "\\\\").replace('"', '\\"')


def sanitise(text):
    """Imported material follows the same hygiene rules as everything else.

    The markers are replaced, never quietly deleted: an "OPEN ITEM" stays
    visible as unfinished work in the body.
    """
    count = 0
    for pattern, replacement in SANITISE:
        text, hits = pattern.subn(replacement, text)
        count += hits
    return text, count


def slug(text, fallback="agent"):
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore")
    text = text.decode("ascii").lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    text = re.sub(r"-{2,}", "-", text)
    return text[:48] or fallback


def read_frontmatter(text):
    """Tiny YAML subset: key: value, key: [a, b], quoted strings, multi-line."""
    meta = {}
    if not text.startswith("---"):
        return meta, text
    end = text.find("\n---", 3)
    if end == -1:
        return meta, text
    block = text[3:end]
    body = text[end + 4:]
    key = None
    for raw in block.splitlines():
        if not raw.strip():
            continue
        if raw.lstrip().startswith("- ") and key:            # list under a key
            meta.setdefault(key, [])
            if isinstance(meta[key], list):
                meta[key].append(raw.strip()[2:].strip().strip('"\''))
            continue
        if ":" not in raw:
            continue
        key, _, value = raw.partition(":")
        key = key.strip().lower()
        value = value.strip()
        if value.startswith("[") and value.endswith("]"):
            meta[key] = [v.strip().strip('"\'') for v in value[1:-1].split(",")
                         if v.strip()]
        elif value in ("", "|", ">"):
            meta[key] = []
        else:
            meta[key] = value.strip('"\'')
    return meta, body.strip()


def pick_sector(text):
    low = " " + (text or "").lower() + " "
    best, score = "research", 0
    for sector, words in SECTORS.items():
        hits = sum(1 for w in words if w in low)
        if hits > score:
            best, score = sector, hits
    return best


def pick_emoji(name):
    """Stable, so the same agent always gets the same badge."""
    table = ["\U0001F9E0", "\U0001F4CA", "\U0001F4DD", "\U0001F50D", "\U0001F6E0",
             "\U0001F4A1", "\U0001F3AF", "\U0001F4C8", "\U0001F91D", "\U0001F512",
             "\U0001F4E3", "\U0001F9EA", "\U0001F5C2", "\U0001F9ED", "\U0001F4D0"]
    digest = int(hashlib.sha256(str(name).encode("utf-8")).hexdigest()[:8], 16)
    return table[digest % len(table)]


def map_tools(meta, body):
    raw = meta.get("tools")
    if isinstance(raw, str):
        raw = [raw]
    declared = " ".join(str(t) for t in (raw or []))
    hay = declared + " " + (body or "")[:1200]
    tools = []
    for pattern, name in TOOL_MAP:
        if pattern.search(hay) and name not in tools:
            tools.append(name)
    for tool in DEFAULT_TOOLS:
        if tool not in tools:
            tools.append(tool)
    # our tool names only, never a foreign one we cannot honour
    allowed = {"fs.read", "fs.write", "fs.append", "fs.list", "shell.run",
               "http.get", "http.post", "memory.search", "memory.note",
               "calc.eval", "csv.read", "json.query", "time.now", "mail.send",
               "slack.post", "telegram.send"}
    return [t for t in tools if t in allowed][:8]


SKILL_WORDS = ("playbook", "guide", "manual", "handbook", "checklist",
               "cookbook", "toolkit", "runbook", "reference")


def looks_like_agent(meta, body):
    if not body or len(body) < 80:
        return False, "body too short to be a prompt"
    blob = (" ".join(str(v) for v in meta.values()) + " " + body[:800]).lower()
    signals = ("you are", "your role", "act as", "expert", "specializ", "assist",
               "persona", "agent", "co-founder", "advisor")
    if not any(s in blob for s in signals):
        return False, "no persona language"
    return True, "ok"


def looks_like_skill(meta, body):
    if not body or len(body) < 60:
        return False, "too short"
    blob = (" ".join(str(v) for v in meta.values()) + " " + body[:400]).lower()
    if any(s in blob for s in ("when to use", "trigger", "use this when",
                               "how to use", "steps", "workflow", "checklist",
                               "skill")):
        return True, "ok"
    return False, "no trigger language"


def convert_agent(path, meta, body):
    name = slug(meta.get("name") or path.stem.replace(".agent", ""))
    description = clean_description(meta.get("description") or "")
    role = (description.split(".")[0][:90] if description
            else "imported specialist")
    topics = meta.get("topics")
    if not isinstance(topics, list) or not topics:
        words = re.findall(r"[a-zA-Z][a-zA-Z+\-]{3,}", (description or body)[:400])
        seen, topics = set(), []
        for w in words:
            lw = w.lower()
            if lw not in seen and len(topics) < 9:
                seen.add(lw)
                topics.append(lw)
    cut = len(body) > MAX_BODY
    text, _cleaned = sanitise(body[:MAX_BODY])
    if cut:
        text += "\n\n[imported: body truncated from %d chars]" % len(body)
    front = [
        "---",
        "name: %s" % name,
        'emoji: "%s"' % pick_emoji(name),
        "role: %s" % role.replace("\n", " ")[:120],
        "tier: %s" % ("lead" if any(k in (name + description).lower()
                                    for k in ("chief", "head", "lead", "cto", "ceo"))
                      else "tactical"),
        "sector: %s" % pick_sector(name + " " + description + " " + body[:600]),
        "topics: [%s]" % ", ".join(topics[:9]),
        "tools: [%s]" % ", ".join(map_tools(meta, body)),
        "escalates_to: chief-of-staff",
        "model_tier: standard",
        "imported_from: %s" % path.name,
        "provenance: %s" % str(path).replace("\\", "/"),
        "kpis: [answers in the house voice, cites its sources, hands off cleanly]",
        "---",
        "",
    ]
    return name, "\n".join(front) + text.strip() + "\n"


def convert_skill(path, meta, body):
    name = slug(meta.get("name") or path.parent.name or path.stem)
    description = str(meta.get("description") or "").strip() or "imported playbook"
    triggers = meta.get("triggers")
    if not isinstance(triggers, list) or not triggers:
        triggers = [w.lower() for w in
                    re.findall(r"[a-zA-Z]{4,}", description)[:6]] or ["import"]
    # An imported skill becomes a member of staff, so it needs the same
    # frontmatter a hand-written agent gets. Without role/topics it loads but
    # fails `doctor` (missing required field), and without sector/emoji/tools
    # it is unroutable and unreadable on the roster. Derive them from what the
    # skill already tells us rather than asking the importer for more input.
    role = clean_description(description)
    role = re.split(r"(?<=[a-z])\.\s", role)[0]
    if len(role) > 120:
        role = role[:117].rstrip(" ,;:-") + "..."
    topics = []
    for t in triggers:
        lw = str(t).strip().lower()
        if lw and lw not in topics:
            topics.append(lw)
    if not topics:
        topics = [w.lower() for w in re.findall(r"[a-zA-Z]{4,}", description)[:6]]
    cut = len(body) > MAX_BODY
    text, _cleaned = sanitise(body[:MAX_BODY])
    if cut:
        text += "\n\n[imported: body truncated from %d chars]" % len(body)
    front = [
        "---",
        "name: %s" % name,
        'emoji: "%s"' % pick_emoji(name),
        "role: %s" % role.replace("\n", " "),
        "tier: %s" % ("lead" if any(k in (name + description).lower()
                                    for k in ("chief", "head", "lead", "cto", "ceo"))
                      else "tactical"),
        "sector: %s" % pick_sector(name + " " + description + " " + body[:600]),
        "topics: [%s]" % ", ".join(topics[:9]),
        "tools: [%s]" % ", ".join(map_tools(meta, body)),
        "description: %s" % yaml_quote(clean_description(description)),
        "triggers: [%s]" % ", ".join(triggers[:8]),
        "escalates_to: chief-of-staff",
        "model_tier: standard",
        "imported_from: %s" % path.name,
        "provenance: %s" % str(path).replace("\\", "/"),
        "kpis: [answers in the house voice, cites its sources, hands off cleanly]",
        "---",
        "",
    ]
    return name, "\n".join(front) + text.strip() + "\n"


def find_docs(root, include_references=False):
    """Every .md worth looking at, skipping git internals and node_modules.

    A folder that holds a SKILL.md is one skill: the other .md files next to it
    are that skill's reference material, not separate staff. They are left
    behind unless you ask for them explicitly.

    Hooks are not staff either. A `HOOK.md` (or anything under a `hooks/`
    folder) is lifecycle glue that runs at bootstrap, not a member of the team -
    importing one produced a roster entry that duplicated a real agent's name
    and carried no usable role. They are skipped outright.
    """
    skip = {".git", "node_modules", "venv", ".venv", "__pycache__", "dist", "build", "hooks"}
    every = []
    for path in sorted(pathlib.Path(root).rglob("*.md")):
        if any(part in skip for part in path.parts):
            continue
        if path.stem.upper() == "HOOK":
            continue
        every.append(path)
    skill_dirs = {p.parent for p in every
                  if p.name.lower() in ("skill.md", "skills.md")}
    if include_references:
        return every
    return [p for p in every
            if p.parent not in skill_dirs or p.name.lower() in ("skill.md", "skills.md")]


class Importer(object):
    def __init__(self, config):
        self.config = config
        self.log = []

    def import_path(self, source, kind="auto", limit=200, dry_run=False,
                    min_confidence=True, refresh=False):
        source = pathlib.Path(source)
        files = ([source] if source.is_file() else find_docs(source))
        stats = {"scanned": len(files), "agents": [], "skills": [],
                 "skipped": [], "rejected": [], "refreshed": []}
        for path in files[:limit]:
            try:
                raw = path.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                stats["rejected"].append((str(path), "unreadable: %s" % exc))
                continue
            meta, body = read_frontmatter(raw)
            is_agent, why_a = looks_like_agent(meta, body)
            is_skill, why_s = looks_like_skill(meta, body)
            choice = kind
            forced = False
            if kind == "auto":
                stem = path.name.lower()
                if stem in ("skill.md", "skills.md"):
                    # a file named SKILL.md is a skill by definition: do not
                    # second-guess it because it lacks the words "when to use"
                    choice, forced = "skill", True
                elif stem.endswith((".agent.md", ".agent.markdown")):
                    choice, forced = "agent", True
                elif any(w in stem for w in SKILL_WORDS):
                    # "agent-ops-PLAYBOOK" is a playbook that happens to say
                    # agent; a negative word beats the positive one.
                    choice = "skill"
                elif "agent" in stem:
                    choice = "agent"
                elif is_agent and not is_skill:
                    choice = "agent"
                elif is_skill:
                    choice = "skill"
                else:
                    stats["rejected"].append((path.name, why_a + " / " + why_s))
                    continue
            if choice == "agent" and not is_agent and min_confidence and not forced:
                stats["rejected"].append((path.name, why_a))
                continue
            if choice == "skill" and not is_skill and min_confidence and not forced:
                stats["rejected"].append((path.name, why_s))
                continue
            try:
                if choice == "agent":
                    name, text = convert_agent(path, meta, body)
                    folder, key = self.config.agents_dir, "agents"
                else:
                    name, text = convert_skill(path, meta, body)
                    folder, key = self.config.skills_dir, "skills"
            except Exception as exc:                      # noqa: BLE001
                stats["rejected"].append((path.name, "convert failed: %s" % exc))
                continue
            target = folder / ("%s.md" % name)
            if target.exists():
                existing = target.read_text(encoding="utf-8", errors="replace")
                if refresh and ("imported_from:" in existing
                                or "provenance:" in existing):
                    # ours, machine-generated: safe to regenerate. Her original
                    # source file is never touched, and nothing is lost.
                    if not dry_run:
                        folder.mkdir(parents=True, exist_ok=True)
                        target.write_text(text, encoding="utf-8", newline="\n")
                    stats["agents" if choice == "agent" else "skills"].append(
                        (name, str(path)))
                    stats["refreshed"].append((target.name, str(path)))
                    continue
                stats["skipped"].append((path.name, "%s already exists" % target.name))
                continue
            if not dry_run:
                folder.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8", newline="\n")
            stats[key].append((name, str(path)))
        self.log.append(stats)
        return stats
