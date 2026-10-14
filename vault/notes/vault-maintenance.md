---
type: concept
aliases: [vault-maintenance, maintaining the vault]
---
# Keeping the vault healthy

The vault is maintained by five agents, and the split of who may write is the
whole design. It is not decoration.

| Agent | Writes? | Cadence |
|---|---|---|
| `vault-ingestor` | new pages only | when material lands |
| `vault-linker` | links only | after an ingest, or weekly |
| `vault-reviewer` | no | weekly |
| `vault-graph-analyst` | no | monthly |
| `vault-curator` | no — proposes only | quarterly |

Four of the five cannot write. The two that can have the narrowest instructions.

## The single number to watch

**Orphan rate** — the share of pages nothing links to.

A rising orphan rate means ingestion is running without linking. That is the usual
way a vault quietly stops being useful, while still looking busy. If it climbs,
the fix is a linking pass, not more notes.

## Measuring it

```bash
python megha.py vault            # read-only health report
python megha.py vault --json     # the same numbers, machine-readable
```

The report gives pages, words, links, average degree, orphan rate, broken links,
stubs and the most-linked pages. It never edits a page.

Record a pass afterwards, so the *why* is kept next to the *what* in git:

```bash
python -m kernel.vault --log "linked 12 pages after the Q3 import"
```

## Related

- [[glossary]]
- [[index]]
