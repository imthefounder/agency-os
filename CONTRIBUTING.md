# Contributing

Run the suite before anything else:

```bash
python3 agency.py test
```

It runs offline, in a temporary copy of the workspace, and it is fast.

## The house rules

- **Standard library only.** A pull request that adds a dependency will be
  asked to justify itself against a three-year lifespan on a locked-down
  machine.
- **No invented facts in any file** — including docs. If you cannot source it,
  do not write it.
- **English only**, everywhere.
- **Tests come with the change.** New tool, new sandbox test. New agent, and the
  roster checks cover it automatically — but every agent prompt must contain a
  truthfulness guardrail, which the suite enforces.
- **No deletion of user data by agents.** Add a tool that removes files and it
  will be rejected.

## Good first contributions

- A new agent for a job this roster does not cover (see `docs/AGENTS.md`).
- A new playbook in `skills/` with real triggers (see the existing ones; they
  are short on purpose).
- A provider preset in `kernel/config.py` (one line).
- A test for behaviour that is currently only asserted in prose.

## Style

Short functions, no clever metaprogramming, docstrings that explain why rather
than what. Comments earn their line. If a reader needs the surrounding system to
understand a function, the function is too big.
