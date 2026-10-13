# Changelog

## 1.0.0 — first release

- Zero-dependency kernel: markdown-frontmatter parser, agent loader, router,
  orchestrator (plan → delegate → review → synthesize), memory, sandboxed tools,
  journal, skills, queue, scheduler, local dashboard.
- 29 agents across five sectors, preloaded for a venture partner whose fund is
  built on cultural leaders.
- 12 playbooks matched by trigger, including the approval gate and crisis
  response.
- Profile system: self, world, voice, goals, network, rules, corrections, facts.
- Offline demo mode: the entire machine runs with no API key and no network.
- 14 providers auto-detected, including local Ollama.
- Test suite covering the parser, roster, router, memory, sandbox escapes, API
  response shapes, the orchestrator, CLI, dashboard routes and profile honesty.
  **223 tests, all green offline** (`python3 agency.py test`), plus a node
  harness that runs the dashboard's own shipped JS.

### Verified on a real model (DeepSeek, 2026-10-13)
- Team run end to end: plan → three agents → synthesis → critic review →
  revision pass → deliverable, 46,308 tokens, honest `UNVERIFIED` markers.
- Single run that wrote an artifact and refused to invent an LP name, asking for
  the two facts it actually needed.
- Dashboard driven in a browser: a job submitted from the composer came back
  `done` with the review score rendered.

### Found by testing, then fixed
- Agents called `fs.list` with a `glob` argument. Tools now accept common
  argument aliases and name their expected inputs in the error.
- The dashboard's Run button failed silently when the mode pill had no `on`
  class. Errors are now surfaced on screen, and the mode read is defensive.
- `@agent` typed into the composer was ignored in favour of the dropdown, while
  the placeholder promised the opposite.
- `meta.json` carried no review verdict, so the dashboard could not show a
  score. Every run and ask now records one.
- `ask` was invisible to the journal. It is now auditable like any other run.
- Onboarding wrote one file (`self.md`) while the docs claimed goals, voice and
  rules. It now writes one document per answer.
- `doctor` wrote its sandbox probe into the audit trail it is supposed to
  protect. It now probes `outbox/` and separately asserts that `journal/` writes
  are blocked.
