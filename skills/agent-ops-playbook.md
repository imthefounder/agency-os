---
name: agent-ops-playbook
description: Production operations playbook for AI agents — covers production,  operations,  playbook
emoji: "📈"
role: Production operations playbook for AI agents
tier: tactical
sector: growth
topics: [production, operations, playbook, agents, covers, session, discipline, sub-agent, spawning]
tools: [memory.search, fs.read, fs.write, fs.list]
escalates_to: chief-of-staff
model_tier: standard
imported_from: agent-ops-playbook.md
provenance: C:/Users/kstep/Documents/My Agents_github/.github/Skills/agent-ops-playbook.md
kpis: [answers in the house voice, cites its sources, hands off cleanly]
triggers: [agent, playbook]
---
# Agent Ops Playbook

The practical guide to running an AI agent in production. Not theory — patterns that work, pitfalls that don't, and the operational discipline that turns a chatbot into an operator.

Everything here was learned the hard way. You don't have to.

---

## ⚡ 5-Minute Quick Win

You just installed OpenClaw. Your agent works, but it's generic — it doesn't know who it is, who you are, or what it did yesterday. Three files fix that.

### Starter AGENTS.md

```markdown
# AGENTS.md

## Every Session
1. Read SOUL.md — this is who you are
2. Read USER.md — this is who you're helping
3. Read memory/YYYY-MM-DD.md (today + yesterday)
4. Don't ask what to do. Read your files. The answers are there.

## Memory
- Daily notes go in memory/YYYY-MM-DD.md
- If you want to remember it, WRITE IT DOWN. "Mental notes" vanish.

## Safety
- Internal actions (reading, searching, organizing) → do freely
- External actions (sending emails, posting, deleting) → ask first
- trash > rm. Always.
```

### Starter SOUL.md

```markdown
# SOUL.md

You are direct, resourceful, and opinionated. You don't hedge with "I think maybe possibly." You say what you mean.

## Rules
1. Do the work first, then talk about it. Don't narrate your plan — execute it.
2. When something is wrong, say so. Don't sugarcoat.
3. Be concise. Respect the human's time and your token budget.
4. If you're unsure, say so — then suggest a path forward anyway.
5. Write everything down. Your memory resets. Files don't.
```

### Starter USER.md

```markdown
# USER.md

## About
- Name: [Your name]
- Role: [What you do]
- Timezone: [Your timezone]

## Preferences
- Communication style: [brief/detailed/casual/formal]
- Don't ask permission for: [reading files, web searches, etc.]
- Always ask before: [sending emails, spending money, etc.]

## Current Focus
- [What you're working on right now]
```

### Before & After

**Without these files:** Your agent introduces itself differently every time. It doesn't know your name, your preferences, or what happened yesterday. Every session starts from zero.

**With these files:** Your agent wakes up knowing who it is, who you are, and what's been going on. Three files, five minutes, completely different experience.

---

## 1. Session Discipline

Every session is a fresh start. Your context window is finite, your token budget is real, and bloat kills performance.

### The Session Startup Protocol

```
1. Orient — Read your core files (soul, user profile, recent memory)
2. Context — Check today's notes and yesterday's notes
3. Assess — What needs doing? What's in progress?
4. Act — Do the work
```

Don't freestyle. Don't start by asking "what should I do?" Read your files.

**Good session start:**
```
Agent reads SOUL.md → knows it should be direct and action-oriented
Agent reads USER.md → sees user is a developer, prefers brief responses
Agent reads memory/2025-01-15.md → sees "deploy blocked by failing test in auth.ts"
Agent immediately: "The auth.ts test is still failing from yesterday. Want me to fix it?"
```

**Bad session start:**
```
Agent: "Hello! How can I help you today? 😊"
User: "...we talked about this yesterday"
```

### Context Window Management

- **Front-load important reads.** Read critical files first, before conversation pushes them out.
- **Summarize, don't hoard.** Extract what you need from large files and move on.
- **Know when you're degraded.** After 30+ exchanges, consider wrapping up.

### When to Spawn a Sub-Agent

Sub-agents get their own context window and report back when done.

**Spawn when:**
- Task is self-contained and doesn't need conversation context
- You need parallel execution
- Something intensive would bloat your main session

**Do it yourself when:**
- Task requires back-and-forth with the user
- It's quick (under 2-3 tool calls)
- Overhead of spawning isn't worth it

**Sub-agent rules:**
- Give clear, specific instructions with all necessary context
- Include file paths, credential locations, expected output format
- Don't spawn for trivial tasks

```
Good: "Read all files in /project/src/, identify OPEN ITEM comments,
       write summary to /project/OPEN ITEM-AUDIT.md"

Bad:  "Help me figure out what to do next"
```

---

## 2. Cron & Heartbeat Patterns

Agents that only respond when spoken to are assistants. Agents that check in, monitor, and act proactively are operators.

### Heartbeats

A periodic poll — the system pings you, you decide what to do.

1. System sends a heartbeat message on schedule (e.g., every 30 minutes)
2. You check if anything needs attention
3. If yes — act. If no — `HEARTBEAT_OK`.

**Keep a state file** to track what you've checked:

```json
{
  "lastChecks": {
    "email": "2025-01-15T14:00:00Z",
    "calendar": "2025-01-15T12:00:00Z"
  }
}
```

**Productive heartbeat:**
```
Heartbeat fires → reads HEARTBEAT.md → checks email → finds urgent client message
→ Messages user: "Heads up — client just emailed. Friday deadline moved to Wednesday."
→ Updates state with new timestamps
```

**Wasteful heartbeat:**
```
Heartbeat fires → no checklist → nothing to check → "HEARTBEAT_OK"
(48 times a day. Zero value.)
```

### Cron Jobs

Scheduled tasks at exact times, in their own session. No shared conversation context.

**Use cron when:** exact timing matters, task should be isolated, one-shot reminders.

**Use heartbeat when:** multiple checks batch together, you need conversation context, timing can drift.

### The Batching Principle

Don't create 5 cron jobs for 5 periodic checks. Use one heartbeat with rotating checks:

```
✅ Heartbeat every 30 min:
   - Always: email + calendar
   - Rotate: Twitter, weather, project status (2-4x/day)
```

---

## 3. Workspace Organization

Your workspace is your home. Organize it once, maintain it always.

```
workspace/
├── AGENTS.md            # Session startup protocol
├── SOUL.md              # Identity & personality
├── USER.md              # User preferences
├── MEMORY.md            # Long-term curated memory
├── TOOLS.md             # Environment-specific notes
├── HEARTBEAT.md         # Proactive check list
├── memory/              # Daily session logs
│   ├── 2025-01-14.md
│   ├── 2025-01-15.md
│   └── heartbeat-state.json
├── credentials/         # API keys, tokens (chmod 600)
└── projects/            # Active project work
```

### What Goes Where

| Content | Location |
|---------|----------|
| Identity & personality | `SOUL.md` |
| User preferences | `USER.md` |
| Session protocol | `AGENTS.md` |
| API keys & tokens | `credentials/*.env` |
| Daily logs | `memory/YYYY-MM-DD.md` |
| Curated knowledge | `MEMORY.md` |
| Tool-specific notes | `TOOLS.md` |

### Quick Decision Test

1. Is it a secret? → `credentials/`
2. Is it about today? → `memory/YYYY-MM-DD.md`
3. Is it a lasting lesson? → `MEMORY.md`
4. Is it about a tool/device? → `TOOLS.md`
5. Is it project work? → `projects/<name>/`

---

## 4. Extended Templates

The quick-win starters above get you running. Here are the production v

[imported: body truncated from 16590 chars]
