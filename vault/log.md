---
type: log
---
# Maintenance log

One line per maintenance pass, newest last. Written by
`python -m kernel.vault --log "..."`. If a pass changed pages, the git commit is
the record of *what*; this is the record of *why*.

- 2026-10-13 — vault created, seeded with the five pages that describe the
  workplace itself (index, how-the-workplace-thinks, the-roster, approvals,
  glossary, vault-maintenance). Cross-linked on creation so it starts at a zero
  orphan rate; an empty vault would have measured "healthy" while teaching
  nothing.
- 2026-10-13 19:24 — ported the self-maintaining vault pattern from second-brain-os: 5 agents (write asymmetry), kernel/vault.py read-only metrics, 13 tests
