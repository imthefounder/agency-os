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

A workforce of 52 agents — a curated core of 29 you would write by hand, plus
23 imported from existing markdown libraries. A chief of staff, a deal scout, a diligence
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
| `python3 agency.py providers --probe` | Are my keys alive? One tiny call per lane |
| `python3 agency.py telegram` | Answer her from her phone (long polling) |
| `python3 agency.py approvals` | What is waiting for a yes |
| `python3 agency.py approve <id>` | Release a staged outbound action, once |
| `python3 agency.py deny <id>` | Kill it |
| `python3 agency.py schedule describe` | The exact Task Scheduler / cron line, nothing touched |
| `python3 agency.py schedule install` | Let the OS run the queue every 15 minutes |
| `python3 agency.py schedule show` | Is the tick installed? |
| `python3 agency.py schedule remove` | Undo it |
| `python3 agency.py team "a goal"` | Same as `run --mode team` |

Every command takes `--json` where it makes sense, so the whole thing can be
scripted or driven by another program.

## The curated core (29 agents)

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

## Give it your own keys

She does not need anyone's permission or anyone's account. Three steps:

```bash
cp .env.example .env      # then paste her keys into .env
python3 agency.py providers --probe      # which lanes answer right now
python3 agency.py config                 # what it picked, and what it costs
```

Rules the code enforces, so nothing here depends on good behaviour:

* **Keys live in `.env` or the real environment, never in a prompt.**
  `.env` is gitignored, and `doctor` fails if a key ever shows up in a tracked file.
* **One dead key never stops the work.** Every lane that has a key is tried in
  order; the run reports which lanes failed, in `stats["lane_failures"]`.
  Today that list is short and honest: DeepSeek is the only live lane on this
  machine, which is why failover is not a nicety.
* **Nothing leaves the machine without her yes.** `mail.send`, `slack.post`,
  `telegram.send` and `http.post` are behind an approval gate implemented in
  `kernel/approvals.py`. An agent that wants to send gets back
  `approval_id: APR-...`; the exact payload is written to
  `outbox/pending/<id>.json`; nothing goes out until she runs
  `agency.py approve <id>` (or `/approve <id>` from her phone). Tickets are
  single use and bound to a digest of the exact payload, so approving "send the
  brief to X" cannot be replayed as "send anything to anyone".
* **Read-only tools are not gated.** Reading, searching, calculating and
  writing inside the repo need no ticket.

To turn on sending, add SMTP or webhook credentials and set
`"allow_network": true` in `agency.json`. Until then the outbound tools refuse
with a plain reason and send nothing.

## A day on it

```bash
python3 agency.py run "Monday: decisions needed, portfolio nudges, LP draft" --mode team
python3 agency.py telegram        # leave this running; her phone is the front door
python3 agency.py schedule install --every 15
```

* **Parallel.** A team run now executes its agents on a thread pool
  (`max_parallel`, default 3) and merges results in plan order, so slow agents
  do not delay the others and the deliverable is still deterministic. One agent
  failing does not take the run down - it is recorded as `agent_failed` and the
  rest carry on. Observed concurrency is reported in `stats["max_concurrent"]`.
* **Telegram.** Long polling, no open port, allowlisted chat ids only. `/ask`,
  `/team`, `/agents`, `/status`, `/approvals`, `/approve`, `/deny`. Every
  message becomes a real journalled run, and a failed run is reported as failed
  rather than dressed up.
* **The tick.** `jobs due` is idempotent; the scheduler runs it. Nothing in this
  repo schedules itself, and `schedule remove` undoes it.

## Where the staff came from

This did not start from a blank page. `agency.py import` reads agent markdown
from anywhere and maps it onto the roster: `name`, `description`, `tools`,
persona language in the body, and for skills the trigger line.

```bash
python3 agency.py import "path/to/your/agents" --dry-run
python3 agency.py import "path/to/your/agents"
```

What is on staff now, and where each member came from:

* **23 agents** imported into a roster of 52: 12 from
  `My Agents_github/.github/agents` (the CTO, CFO, CLO, CMO, CCO and sales
* **117 playbooks** imported into a library of 129, from
  `My Agents_github/.github/Skills` and the `Fortune 100 AI Prompt Library`.
* Three files that arrived named `*-playbook` / `*-guide` were re-filed from the
  roster into the playbook library: a playbook is a play, not a person.
* Reference files sitting next to a `SKILL.md` (its `references/`, notes,
  decision trees) are recognised as that skill's material, not as staff.

The importer is **add-only**: an existing agent or skill file is never
overwritten. Run it twice and the second run imports nothing and says so.
Every file it declines to use is listed with the reason, and the provenance of
every imported member is recorded in its own frontmatter (`provenance:`).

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
