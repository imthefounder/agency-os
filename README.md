# MegHA OS

**A multi-agent workplace that runs on your machine, knows your world, and
proves its work.**

No dependencies. No install. No server to rent. Python 3.8+ and a terminal.

```bash
git clone https://github.com/<you>/agency-os
cd agency-os
python3 megha.py demo          # the whole workplace, offline, in 20 seconds
python3 megha.py serve         # dashboard at http://127.0.0.1:8765
```

Then, when you want real answers instead of the offline demo: put one API key in
`.env`, and the same commands start writing actual work.

---

## The easiest way to install

1. Click the green **Code** button on this page, then **Download ZIP**.
2. Unzip it, and open the MegHA OS folder that comes out.

**Windows** — double-click `Start MegHA OS.bat`.

**macOS** — double-click `start-megha.command`. The first time, right-click it and
choose **Open**, then **Open** again — that clears the warning macOS puts on anything
downloaded from a browser. If macOS offers to install Xcode developer tools, say no:
MegHA OS brings its own Python, about 25 MB, fetched once on the first run.

Either one opens the dashboard at `http://127.0.0.1:8765`. Nothing is installed
system-wide, no admin password is needed, and the window stays open while you work.

---

## From your desktop

Python 3.8 or newer, and that is the whole install list. No pip, no node, no Docker.
If your machine has no Python at all, the macOS launcher fetches its own copy into
the folder — about 25 MB, no installer, no admin password, no Xcode.

**Windows.** Open the folder and double-click **`Start MegHA OS.bat`**. It checks
that Python actually runs (the Microsoft Store's `python` alias does not), verifies
the install, opens the dashboard at `http://127.0.0.1:8765`, and prints how to stop
it. No Python yet? It says so, with the one page to visit and the one box to tick.

**macOS.** Double-click **`start-megha.command`**. The first time, macOS may ask
twice — right-click the file, choose **Open**, then **Open** again. That clears
Gatekeeper for good. It does the same thing the Windows file does.

**Then the welcome screen.** Whichever way you started it, the dashboard's first
page is the welcome wizard: it shows the profile that came with the folder (keep it
or replace it — your version is saved beside the original, never over it), asks for
one model key, and says where everything lives. Skip any of it; the **Welcome** tab
brings it back.

### Make it yours: replace the sample profile

The folder ships with a sample profile — one real person's job — so the first demo
is not blank. Every agent call carries that profile, so it is not yours until you
replace it. The launchers ask the eight questions on the first run and move the
sample to `archive/profile-shipped-<date>/` (moved, never deleted).

Do it in a terminal, any time:

```bash
python3 megha.py init --fresh      # archive the sample, interview you, write your profile
python3 megha.py memory show       # read back what every agent now knows about you
```

- `--fresh` moves `profile/self.md`, `world.md`, `voice.md`, `goals.md`,
  `network.md`, `rules.md`, `corrections.md` and `facts.jsonl` to
  `archive/profile-shipped-<date>/` and writes yours in their place. Press enter
  to skip a question; edit any `profile/*.md` file by hand later.
- `--if-needed` (what the two double-click launchers pass) does nothing unless the
  sample is still unclaimed, so it never asks twice.
- No `--fresh`: `init` leaves the shipped files alone and writes your answers to
  `profile/<name>.local.md`, which memory reads instead of the shipped twin.

Nothing is lost either way: the sample stays in `archive/` and your own answers are
plain markdown you can open in any editor.

If macOS offers to install Xcode command line tools while it starts, you do not need
them — that is 2 GB for a Python that macOS stopped shipping. The launcher skips
Apple's stub and downloads a small private Python into the folder instead. Say no to
Xcode, or just let MegHA OS finish first.

If macOS says the file **cannot be executed** or **you do not have appropriate
privileges**, the download stripped the file's executable bit. Two ways back, no
apologies needed:

```bash
cd ~/Downloads/meg-ha-os     # wherever you unzipped it
bash start-megha.command     # runs it, no permissions needed at all
```

```bash
chmod +x start-megha.command # or give the bit back, once, then double-click
```

**Any terminal, any OS.**

```bash
python3 megha.py            # what it is, and how to put your key in
python3 megha.py doctor     # is everything wired?
python3 megha.py demo       # the whole team runs, no key needed
```

The dashboard, the command line and Telegram all drive the **same** engine and
write to the **same** run journal, so a brief started on your phone shows up in
the dashboard's history.

### Your keys, and only your keys

Nothing is bundled. There is no key in this repo, and a test fails the build if
one ever appears in a tracked file.

**One key, walkthrough with DeepSeek** (full version: `docs/MAKE-IT-YOURS.md`):

1. Go to **https://platform.deepseek.com**, sign in, **API keys → Create new API
   key**, copy it (`sk-...`, shown once). Add credit under **Billing → Top up**.
2. Paste it into the folder - any one of:
   - `python3 megha.py keys` (DeepSeek is the first line),
   - `.env` → `DEEPSEEK_API_KEY=sk-...`,
   - the dashboard → **Settings** → **Your model keys** → `DEEPSEEK_API_KEY`.
3. Check it:

```bash
python3 megha.py config             # provider deepseek | model deepseek-chat | key_present True
python3 megha.py providers --probe  # one tiny real call per lane: live or dead, and why
python3 megha.py ask "Say hello in one line"
```

`providers` prints the source next to every lane - `from .env`, `from
environment`, `from agency.json` - so it is always obvious whose key is paying
for the call. With no key at all, it still runs: offline demo mode, with every
answer labelled as such. To change the model, edit `"model"` in `agency.json`
(`deepseek-reasoner` is the reasoning model) and run `config` again.

## What this is

A workforce of 66 agents — a curated core of 29 you would write by hand, plus
37 imported from existing markdown libraries. A chief of staff, a deal scout, a diligence
analyst, an LP-relations lead, a memo writer, a summit producer, a critic, and
twenty-two more — that share one memory of who you are and what you are working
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
| `python3 megha.py demo` | The full workplace end to end, offline |
| `python3 megha.py init` | The interview: writes your profile, goals, voice, rules |
| `python3 megha.py init --fresh` | Archive the shipped sample profile, then write yours in its place |
| `python3 megha.py init --fresh --if-needed` | The launchers' call: ask only while the sample is unclaimed |
| `python3 megha.py doctor` | 16-point self-test: roster, sandbox, provider, memory, tests |
| `python3 megha.py agents` | The workforce, grouped by sector |
| `python3 megha.py hire NAME --role "..." --topics a,b` | Add an agent |
| `python3 megha.py access list` | Who may reach what, outside the workplace root |
| `python3 megha.py access grant "~/Desktop"` | Let agents read one path outside the root |
| `python3 megha.py access grant "~/Desktop" --write` | ...and change files there, not just read |
| `python3 megha.py access revoke "~/Desktop"` | Take the grant back |
| `python3 megha.py ask "one small task"` | One agent, one answer |
| `python3 megha.py run "a real goal" --mode team` | Route, plan, delegate, review, deliver |
| `python3 megha.py team "a real goal"` | Shorthand for a team run |
| `python3 megha.py run "a goal" --mode swarm --team-size 36` | Put the whole bench on it, 36 agents at once |
| `python3 megha.py skills` | The playbooks and what triggers them |
| `python3 megha.py memory show` | Everything currently known about you |
| `python3 megha.py memory search "lp update"` | Ask memory a question |
| `python3 megha.py memory remember "fact" --source "where"` | Teach it something |
| `python3 megha.py memory correct "right version" --about "what was wrong"` | Override a fact |
| `python3 megha.py facts` | Raw facts with sources |
| `python3 megha.py brain "fund II"` | One query across memory, the vault, the playbooks and the roster — every hit labelled with where it came from |
| `python3 megha.py task add "..." --priority 1` | Queue work |
| `python3 megha.py task list` | What is queued |
| `python3 megha.py jobs list` | Recurring work |
| `python3 megha.py jobs due` | Run everything that is due (put this on a schedule) |
| `python3 megha.py runs` | Run history with tokens and review scores |
| `python3 megha.py runs <run_id>` | One run, in full |
| `python3 megha.py stats` | Token spend, failures, busiest agents, memory size |
| `python3 megha.py serve` | The dashboard |
| `python3 megha.py web check` | Is the machine online, is there a browser, is a search key wired |
| `python3 megha.py web search "augmenting human intellect"` | Results from your key if you have one, otherwise a best-effort pass through DuckDuckGo and the machine's own browser |
| `python3 megha.py web browse https://...` | One page, rendered the way a browser renders it, as text |
| `python3 megha.py config` | Active provider, model, budgets, tool limits |
| `python3 megha.py test` | The test suite |
| `python3 megha.py providers --probe` | Are my keys alive? One tiny call per lane |
| `python3 megha.py telegram` | Answer her from her phone (long polling) |
| `python3 megha.py approvals` | What is waiting for a yes |
| `python3 megha.py approve <id>` | Release a staged outbound action, once |
| `python3 megha.py deny <id>` | Kill it |
| `python3 megha.py schedule describe` | The exact Task Scheduler / cron line, nothing touched |
| `python3 megha.py schedule install` | Let the OS run the queue every 15 minutes |
| `python3 megha.py schedule show` | Is the tick installed? |
| `python3 megha.py schedule remove` | Undo it |
| `python3 megha.py keys` | Paste or change your model keys; they land in `.env`, nowhere else |
| `python3 megha.py vault` | The workplace's own knowledge base: pages, links, orphans, broken links |
| `python3 megha.py vault --json` | The same numbers, machine-readable |
| `python3 megha.py vault --log "what you did"` | Record a maintenance pass in `vault/log.md` |
| `python3 megha.py retention` | What would be archived, and why nothing is ever deleted |
| `python3 megha.py retention apply` | Archive cold runs and staged items now (moves, never deletes) |
| `python3 megha.py team "a goal"` | Same as `run --mode team` |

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
with it — `profile/goals.md` is the fastest way to re-aim all 29 at once.

## The vault (the workplace's own knowledge base)

`vault/` holds plain markdown pages joined by double-bracket links, and five
agents look after it. The split is what matters: the agents that *analyse* the
vault cannot write to it. Only the ingestor (new pages) and the linker (links)
may change anything, and the curator may only *propose* removals — which it
does, because nothing here is ever deleted.

`python3 megha.py vault` measures it and prints the health report. The number
worth watching is the **orphan rate**: the share of pages nothing links to. A
rising orphan rate means ingesting is running without linking, which is how a
knowledge base quietly stops being useful while still looking busy. The cure is
a linking pass, not more notes.

Every agent is told the vault exists. Its memory block ends with the page list
and one instruction — read a page with `fs.read` before reporting that nothing
is on file. Without that line an agent will answer "there is no information on
this company" while the material sits two directories away, which is worse than
not having the vault at all: it is a confident wrong answer.

## Pages: the part you can change

The vault is the workplace's memory; **Pages** is where you edit your own writing.
Every markdown file it is allowed to touch - `vault/`, `docs/`, `notes/`,
`outbox/` - is listed with its word count, searchable by name or folder, and
clickable. Open one and you get an editor.

Two limits, both there so you can never lose work: a page must resolve inside the
workplace, and every save archives the previous version under `archive/edits/`
before writing. Nothing is overwritten in place, and nothing is ever deleted.

The list and the editor fill the window rather than sitting in a letterbox, and the
`⛶` button lifts the editor out of the layout entirely when a long page needs all of
it. Escape puts it back.

## Services: one box per tool, and the key stays yours

Settings lists the tools a fund partner already lives in - Calendly, Notion, Slack,
Linear, Google Workspace, Stripe and forty-nine more. Each one gets a box to paste a
key into, because the point of the screen is to hand over a credential, not to read a
brochure.

A key is written to `.env` beside `megha.py`, which is never committed, and it is read
back masked only - the value never returns to the page, a toast, or the journal. The
variable each key is stored under is derived from the tool, so a box can only ever
write that tool's own name: `PATH`, `LD_PRELOAD` and everything else are refused in the
config layer rather than merely left off the screen. Type `-` to clear one.

Standing jobs live on **Command**, next to the box where you run something once.

## How a run actually goes

```
you: python3 megha.py run "Prepare Monday: decisions needed, portfolio nudges, LP draft"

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
python3 megha.py config  # confirm what it picked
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
python3 megha.py test
```

The suite runs offline, in a throwaway copy of the workspace, and covers the
markdown parser, roster integrity (including that every agent prompt contains a
truthfulness guardrail), routing, memory and corrections, the tool sandbox and
its escape attempts, response parsing for both API shapes, the orchestrator
end to end, the queue and scheduler, every CLI command, the dashboard's HTTP
routes, and profile integrity.

## Layout

```
megha.py             one entry point
kernel/               loader, router, orchestrator, memory, tools, journal, server
agents/ 68 markdown files — 66 agents, 1 reference document, 1 readme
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
python3 megha.py providers --probe      # which lanes answer right now
python3 megha.py config                 # what it picked, and what it costs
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
  `megha.py approve <id>` (or `/approve <id>` from her phone). Tickets are
  single use and bound to a digest of the exact payload, so approving "send the
  brief to X" cannot be replayed as "send anything to anyone".
* **Read-only tools are not gated.** Reading, searching, calculating and
  writing inside the repo need no ticket.

`"allow_network"` is **on** in the `agency.json` that ships, because looking
things up is half the job: `megha.py web search` and `web browse` reach the
network through a wired search key if there is one and through the machine's own
Chrome or Edge if there is not, so "she can search" never depends on buying
anything. The switch is also what `http.get` and the other read tools check.
**Sending is a separate gate and stays shut.** To turn it on, add SMTP or
webhook credentials; until then `mail.send`, `slack.post`, `telegram.send` and
`http.post` refuse with a plain reason, send nothing, and still want an approval
ticket even once they are wired. Set `"allow_network": false` and the machine
goes fully dark again — everything except search and fetch keeps working.

## A day on it

```bash
python3 megha.py run "Monday: decisions needed, portfolio nudges, LP draft" --mode team
python3 megha.py telegram        # leave this running; her phone is the front door
python3 megha.py schedule install --every 15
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

This did not start from a blank page. `megha.py import` reads agent markdown
from anywhere and maps it onto the roster: `name`, `description`, `tools`,
persona language in the body, and for skills the trigger line.

```bash
python3 megha.py import "path/to/your/agents" --dry-run
python3 megha.py import "path/to/your/agents"
```

What is on staff now, and where each member came from:

* **37 agents** imported on top of the 29-agent core, for a roster of 66: nine from
  `gstack`, and the other twenty-eight from the agent folders and the skills library.
  Each imported agent carries the `source:` of the file it came from in its
  frontmatter, so provenance is checkable rather than asserted.
* **Nine of them are `gstack`** — Garry Tan's specialists, MIT licensed, imported
  by `import_gstack.py`: the office-hours strategist, the engineering manager, the
  code reviewer, the QA lead, the design reviewer, the security officer, the
  release engineer, the benchmarker and the investigator. Each is wired to the
  kernel tool that makes the title real rather than decorative — the QA lead gets
  `web.browse`, the reviewer gets `fs.read` — and each one's playbook is the
  procedure it runs, so it loads the procedure instead of paraphrasing it from
  memory. Re-running the import rewrites the same files and never duplicates a name.
* **192 playbooks** in the library: 138 imported from prompt libraries (51 of
  them from the `gstack` import) and 54 written for this repo - the fund's own
  playbooks, 24 original playbooks for small business, non-profits, working
  professionals and everyday life, and the rest the curated core.
* Three files that arrived named `*-playbook` / `*-guide` were re-filed from the
  roster into the playbook library: a playbook is a play, not a person.
* Reference files sitting next to a `SKILL.md` (its `references/`, notes,
  decision trees) are recognised as that skill's material, not as staff.

The importer is **add-only**: an existing agent or skill file is never
overwritten. Run it twice and the second run imports nothing and says so.
Every file it declines to use is listed with the reason, and the provenance of
every imported member is recorded in its own frontmatter (`provenance:`).

## Contributing

Issues and pull requests are welcome. Run `python3 megha.py test` first; the
suite is fast and it will tell you the truth. See `CONTRIBUTING.md`.

## License

MIT. Fork it, rename it, ship it, sell it. Attribution is polite, not required.

## One more thing

The workforce ships pointed at a real person's real world as a worked example:
a partner at a venture firm who runs a fund built on cultural leaders. Replace
`profile/` with your own life and the same 29 agents are aimed at you. That is
the entire configuration story.
