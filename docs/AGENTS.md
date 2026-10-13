# Agents: the schema, and how to hire one

An agent is one markdown file in `agents/`. Frontmatter is the contract; the body
is the system prompt.

```markdown
---
name: grants-scout              # lowercase, hyphenated, matches the file name
emoji: "29"                     # used in listings; text only, keep it simple
role: finds and tracks grants   # what it owns, in a phrase
tier: tactical                  # strategic | tactical
sector: mission                 # command | fund | brand | mission | ops | your own
topics: [grants, funding, rfp, eligibility, deadlines]   # what routes work here
tools: [memory.search, memory.remember, fs.read, fs.write, time.now]
escalates_to: chief-of-staff    # a real agent name, or leave it out
model_tier: standard            # deep | standard | fast (a hint, not a binding)
kpis: [deadline never missed, eligibility verified before applying]
---

You find money, and you never let a deadline pass. Method:
1. ...
```

## Rules that matter

- **`name` must match the filename.** A mismatch is flagged by the test suite.
- **`topics` is how work finds the agent.** Use the words a person would
  actually type, not internal jargon. "memo", "lp update", "hbcu", "crisis" —
  concrete nouns beat abstractions.
- **`tools` must exist.** Unknown tool names fail the roster check.
- **`escalates_to` must be a real agent.**
- **Say what you will not do.** The test suite requires every agent prompt to
  contain a truthfulness guardrail — "never invent", "unverified", "source".
  An agent that cannot refuse is not allowed on the roster.

## Hiring

```bash
python3 agency.py hire grants-scout \
  --role "finds and tracks grants" \
  --sector mission \
  --topics "grants, funding, rfp, deadlines" \
  --tier tactical
```

Or write the file yourself and run `python3 agency.py doctor` to check it. Both
paths are fine; the file is the source of truth.

## Firing, renaming, re-aiming

Delete the file (in git, so it is recoverable) — no other bookkeeping exists.
To change what an agent cares about, edit `topics`. To change how it thinks,
edit the body. To change what it knows about the world, edit `profile/`, which
every agent reads on every call.

## What the roster ships with

29 agents in five sectors: command (chief-of-staff, inbox-triage, briefing-desk,
people-graph, memory-keeper, travel-concierge), fund (deal-scout,
diligence-analyst, memo-writer, terms-analyst, portfolio-ops, lp-relations,
fund-ops), brand (brand-narrative, social-scout, creator-economy-analyst,
writer-editor, keynote-prep, summit-producer), mission (hbcu-pipeline,
hidden-genius-ops, board-briefer, nonprofit-partners, founder-coach) and ops
(researcher, data-analyst, data-ops, automation-smith, critic).

The sectors reflect one real job — a venture partner whose fund is built on
cultural leaders and whose day spans money, culture, and a talent pipeline. Re-cut
the sectors for your own job; nothing in the kernel assumes them.
