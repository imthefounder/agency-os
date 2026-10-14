---
type: reference
---
# The vault

A self-maintaining knowledge base, ported from the "second brain" pattern.

**A folder of markdown pages joined by double-bracket wikilinks.** Not a database,
not a service — files you can read, edit, grep and back up with `git`.

## The rule that makes it safe to let agents near it

Write asymmetry:

| Agent | Writes? | When |
|---|---|---|
| `vault-ingestor` | yes — new pages only | when material lands |
| `vault-linker` | links only | after an ingest, or weekly |
| `vault-reviewer` | no | weekly |
| `vault-graph-analyst` | no | monthly, or when navigation gets hard |
| `vault-curator` | **no — proposes only** | quarterly |

Four of the five cannot write at all. The two that can have the narrowest
instructions. A bad analysis run cannot damage the vault, and every content
change traces back to an ingest or a link pass in the git history.

**The curator proposes removals and never makes them**, and prefers archiving to
deleting, because archived material can come back and deleted material cannot.

## Keeping it healthy

```bash
python megha.py vault              # measure: pages, links, orphan rate
python megha.py vault --json       # the same numbers, machine-readable
python -m kernel.vault --log "..." # record a maintenance pass
```

The number that matters is the **orphan rate**. A rising orphan rate means
ingestion is running without linking — that is the usual way a vault quietly
stops being useful, while still looking busy.

`python megha.py vault` is read-only. It never edits a page.
