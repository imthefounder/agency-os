---
name: self-improvement
emoji: "📣"
role: Injects self-improvement reminder during agent bootstrap
tier: tactical
sector: growth
topics: [injects, self-improvement, reminder, during, agent, bootstrap]
tools: [memory.search, fs.read, fs.write, fs.list]
escalates_to: chief-of-staff
model_tier: standard
imported_from: HOOK.md
provenance: C:/Users/kstep/Documents/My Agents_github/.github/Skills/self-improving-agent-1.0.11/hooks/openclaw/HOOK.md
kpis: [answers in the house voice, cites its sources, hands off cleanly]
---
# Self-Improvement Hook

Injects a reminder to evaluate learnings during agent bootstrap.

## What It Does

- Fires on `agent:bootstrap` (before workspace files are injected)
- Adds a reminder block to check `.learnings/` for relevant entries
- Prompts the agent to log corrections, errors, and discoveries

## Configuration

No configuration needed. Enable with:

```bash
Copilot hooks enable self-improvement
```
