# Agency OS

**A multi-agent workplace that runs on your machine, knows your world, and
proves its work.**

No dependencies. No install. No server to rent. Python 3.8+ and a terminal.

```bash
git clone https://github.com/<you>/agency-os
cd agency-os
python3 agency.py demo          # the whole workplace, offline, in 20 seconds
python3 agency.py serve         # dashboard at http://127.0.0.1:8765
```

Then, when you want real answers instead of the offline demo: put one API key in
`.env`, and the same commands start writing actual work.

---

## What this is

A workforce of 29 named agents — a chief of staff, a deal scout, a diligence
analyst, an LP-relations lead, a memo writer, a summit producer, a critic, and
twenty-five more — that share one memory of who you are and what you are working
on.

You give it a job the way you would brief a person. It routes the work, plans
it, runs the right agents, has a critic attack the result before you see it, and
files the whole thing — transcript and all — on disk.

Everything is a text file. Agents are markdown. Memory is markdown and JSONL.
Playbooks are markdown. There is no database, no vector store, no framework, and
nothing to break on a Tuesday.

## Why it is built this way

- **Zero dependencies.** Standard library only. `python3 agency.py` works on a
  fresh laptop, a locked-down work machine, an airplane, and a friend's phone
  with Termux. No `pip install` that fails at 11pm.
- **Agents are files.** Hiring an agent is creating a markdown file. Editing
  what an agent knows is editing a markdown file. There is no prompt registry,
  no hidden config, no training run.
- **It knows you, and says how it knows.** `profile/` holds who you are, your
  industry, your voice, your goals, your people, your rules, and a list of
  atomic facts with sources. Every agent call carries it.
- **Nothing is invented.** The house rules forbid fabricated facts, forced
  sourcing for every number, and require a `READY FOR APPROVAL` line on anything
  that would leave the building.
- **Everything is auditable.** Each run writes `journal/runs/<id>/` with a
  transcript, the artifacts, and a review verdict — including failed runs.
- **It works with no key at all.** Offline mode renders the exact shape each
  agent would produce, so you can inspect and demo the machine before paying
  anyone a cent.

## Commands

Every command below is real and tested.

| Command | What it does |
|---|---|
| `python3 agency.py` | Welcome screen and the roster at a glance |
| `python3 agency.py demo` | The full workplace end to end, offline |
| `python3 agency.py init` | The interview: writes your profile, goals, voice, rules |
| `python3 agency.py doctor` | 16-point self-test: roster, sandbox, provider, memory, tests |
| `python3 agency.py agents` | The workforce, grouped by sector |
| `python3 agency.py hire NAME --role "..." --topics a,b` | Add an agent |
| `python3 agency.py ask "one small task"` | One agent, one answer |
| `python3 agency.py run "a real goal" --mode team` | Route, plan, delegate, review, deliver |
| `python3 agency.py team "a real goal"` | Shorthand for a team run |
| `python3 agency.py skills` | The playbooks and what triggers them |
| `python3 agency.py memory show` | Everything currently known about you |
| `python3 agency.py memory search "lp update"` | Ask memory a question |
| `python3 agency.py memory remember "fact" --source "where"` | Teach it something |
| `python3 agency.py memory correct "right version" --about "what was wrong"` | Override a fact |
| `python3 agency.py facts` | Raw facts with sources |
| `python3 agency.py task add "..." --priority 1` | Queue work |
| `python3 agency.py task list` | What is queued |
| `python3 agency.py jobs list` | Recurring work |
| `python3 agency.py jobs due` | Run everything that is due (put this on a schedule) |
| `python3 agency.py runs` | Run history with tokens and review scores |
| `python3 agency.py runs <run_id>` | One run, in full |
| `python3 agency.py stats` | Token spend, failures, busiest agents, memory size |
| `python3 agency.py serve` | The dashboard |
| `python3 agency.py config` | Active provider, model, budgets, tool limits |
| `python3 agency.py test` | The test suite |

Every command takes `--json` where it makes sense, so the whole thing can be
scripted or driven by another program.

## The 29 agents

| Sector | Agents |
|---|---|
| **Command** | chief-of-staff, inbox-triage, briefing-desk, people-graph, memory-keeper, travel-concierge |
| **Fund** | deal-scout, diligence-analyst, memo-writer, terms-analyst, portfolio-ops, lp-relations, fund-ops |
| **Brand** | brand-narrative, social-scout, creator-economy-analyst, writer-editor, keynote-prep, summit-producer |
| **Mission** | hbcu-pipeline, hidden-genius-ops, board-briefer, nonprofit-partners, founder-coach |
| **Ops** | researcher, data-analyst, data-ops, automation-smith, critic |

Each one is a markdown file in `agents/` with a role, a sector, the topics that
route work to it, the tools it may use, who it escalates to, how it is measured,
and a full set of instructions. Read any of them; there is nothing hidden.

The roster ships preloaded for a venture partner working at the intersection of
cultural leadership and technology. Change one file and the workforce changes
with it — `profile/goals.md` is the fastest way to re-aim all 28 at once.

## How a run actually goes

```
you: python3 agency.py run "Prepare Monday: decisions needed, portfolio nudges, LP draft"

  -> router picks portfolio-ops (topic match: portfolio, role wording match)
  -> plan:     3 subtasks, each owned by a named agent
  -> portfolio-ops   <- the companies that need a nudge this week
  -> nonprofit-partners <- partner commitments due
  -> lp-relations    <- the LP update opening
  -> critic          <- attacks all three, returns a verdict and a score
  -> chief-of-staff  <- merges into one deliverable
  -> memory write-back: what was decided gets remembered
  [ok] deliverable -> outbox/20261013-141002-prepare-monday.md
```

`journal/runs/<id>/transcript.jsonl` holds every step, the model used, the token
count, and the review. Nothing is hidden, and nothing happens twice without you
knowing why.

## Memory: the part that makes it yours

| File | Holds |
|---|---|
| `profile/self.md` | Who you are and what you are accountable for |
| `profile/world.md` | The industry context every agent must already hold |
| `profile/voice.md` | How anything written should sound — and never sound |
| `profile/goals.md` | The live quarter: outcomes, anti-goals, what always outranks |
| `profile/network.md` | The people graph, with "public figure" kept separate from "relationship" |
| `profile/rules.md` | Hard rules that override agent initiative |
| `profile/corrections.md` | Fixes to the record. These outrank everything above |
| `profile/facts.jsonl` | Atomic sourced facts, written back as the workforce works |

This is the whole trick. The workplace gets smarter because markdown gets
better, not because a model was retrained.

## Providers

Detected automatically from the environment, in this order:
Anthropic, OpenAI, DeepSeek, OpenRouter, NVIDIA NIM, Groq, Cerebras, Together,
Fireworks, Perplexity, Mistral, xAI, Moonshot, Google Gemini — plus any
OpenAI-compatible endpoint you point it at, and **Ollama** for fully local runs.

```bash
cp .env.example .env      # put one key in it
python3 agency.py config  # confirm what it picked
```

With no key at all it runs in offline demo mode, which is honest about being a
demo: it renders the shape each agent would produce and says so in the output.

## Safety

- The tool sandbox cannot escape this folder. Path escapes raise, they do not
  warn. Verified by test.
- Shell and network access are **off by default** and must be enabled
  deliberately, per agent.
- Nothing is ever deleted by an agent. Writes land in `outbox/` or the run
  folder.
- The dashboard binds to `127.0.0.1` only.
- Hard rules in `profile/rules.md` — no invented facts, no unapproved external
  sends, no private information presented as public — are injected into every
  agent call.

## Tests

```bash
python3 agency.py test
```

The suite runs offline, in a throwaway copy of the workspace, and covers the
markdown parser, roster integrity (including that every agent prompt contains a
truthfulness guardrail), routing, memory and corrections, the tool sandbox and
its escape attempts, response parsing for both API shapes, the orchestrator
end to end, the queue and scheduler, every CLI command, the dashboard's HTTP
routes, and profile integrity.

## Layout

```
agency.py             one entry point
kernel/               loader, router, orchestrator, memory, tools, journal, server
agents/               28 markdown agents
skills/               playbooks, matched by trigger
profile/              who you are — the part that makes this yours
tests/                offline test suite
web/index.html        the dashboard, no CDN
journal/runs/         transcripts, artifacts, verdicts
outbox/               finished deliverables
memory/agents/        what each agent has learned
```

## Contributing

Issues and pull requests are welcome. Run `python3 agency.py test` first; the
suite is fast and it will tell you the truth. See `CONTRIBUTING.md`.

## License

MIT. Fork it, rename it, ship it, sell it. Attribution is polite, not required.

## One more thing

The workforce ships pointed at a real person's real world as a worked example:
a partner at a venture firm who runs a fund built on cultural leaders. Replace
`profile/` with your own life and the same 28 agents are aimed at you. That is
the entire configuration story.
