---
name: vault-maintenance
description: The cadence that keeps the knowledge vault healthy — who maintains it, how often, and the one number that says whether it is working. Use when the vault has grown, when pages stop being findable, or when setting up recurring maintenance.
triggers: [vault, knowledge base, maintain, maintenance, orphan, wikilinks, second brain, notes]
---
# Vault maintenance

## When to apply

- Material has landed and needs filing
- The vault has grown and pages are getting hard to find
- Setting up recurring maintenance for a knowledge base
- The user asks what happened to something they wrote down

## The design rule

Maintenance is split by **write access**, and this is the whole design:

| Agent | Writes? | Cadence |
|---|---|---|
| `vault-ingestor` | new pages only | when material lands |
| `vault-linker` | links only | after an ingest, or weekly |
| `vault-reviewer` | no | weekly |
| `vault-graph-analyst` | no | monthly |
| `vault-curator` | no — proposes only | quarterly |

Four of the five cannot write. A bad analysis run cannot damage the vault, and
every content change traces back to an ingest or a link pass in git.

## Procedure

1. **Measure first.** `python megha.py vault` — read-only. Read the orphan rate
   before touching anything.
2. **Ingest** anything outstanding with `vault-ingestor`. One page per idea.
3. **Link** with `vault-linker`. Re-measure; the orphan rate should fall.
4. **Review** with `vault-reviewer` if this is the weekly pass.
5. **Record it.** `python -m kernel.vault --log "..."` — one line, so the *why*
   sits next to the *what* in git.

## The number to watch

**Orphan rate.** Rising means ingesting without linking, which is the usual way a
vault stops being useful while still looking busy. The cure is a linking pass, not
more notes.

## Guardrails

- The curator **proposes** removals and never performs them; anything removed goes
  through the approval gate, and archiving is preferred to deleting.
- Nothing linked from five or more pages is a removal candidate.
- `python megha.py vault` never edits a page.
