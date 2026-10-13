# Architecture

Eight small modules, no framework, no database, no vector store. Every box below
is a file you can read in one sitting.

```
                     agency.py  (entry point, argparse)
                          |
        +-----------------+------------------+
        |                                    |
   kernel.cli                          kernel.server
   (17 commands)                    (dashboard, 127.0.0.1)
        |                                    |
        +-----------> kernel.orchestrator <---+
                          |
   +--------+--------+----+-----+---------+-----------+
   |        |        |          |         |           |
 router  memory   agents     skills    tools      journal
   |        |        |          |         |           |
agents/  profile/ agents/*.md skills/  sandbox   journal/runs/
         facts.jsonl                                        |
                                    memory/agents/*.jsonl <--+
```

## The run, step by step

1. **Route** (`router.py`). The task is scored against every agent: explicit
   `@name` beats everything, then topic keyword overlap, role wording, sector,
   verb hints for artifact types ("draft a memo" → memo-writer, "summarize this
   csv" → data-analyst), and a small bonus for agents that have delivered well
   before. Every decision comes with reasons, and they are shown.
2. **Plan** (`orchestrator.plan`). The chief of staff decomposes the goal into
   owned subtasks as JSON. If the model is off or unhelpful, the router's ranked
   agents become the plan — the loop never stalls for lack of a planner.
3. **Assemble the prompt** (`orchestrator.build_messages`). Agent instructions +
   the profile (ranked, budget-limited) + matched playbooks + the tool list this
   agent is allowed to use + the task. This is the only place a prompt is built.
4. **Work**. Each agent produces its artifact. Agents with tools can request
   them inline; the loop executes up to three rounds and feeds results back.
5. **Review** (`critic`). The deliverable is scored 0-10 with a `pass`/`revise`
   verdict and a `must_fix` list. Anything on `must_fix` triggers one revision
   pass (configurable), owned by the same agent.
6. **Synthesize**. The chief of staff merges the artifacts into one deliverable,
   with attribution for each contribution.
7. **Journal** (`journal.py`). `journal/runs/<id>/` gets `meta.json`,
   `transcript.jsonl`, `artifacts/*.md` and `deliverable.md`.
## What a run leaves on disk

`journal/runs/<id>/meta.json` is the durable record:

| field | meaning |
|---|---|
| `id`, `goal`, `mode`, `started`, `duration_s` | what was asked and how long it took |
| `status` | `ok` or `failed` — a failed run still writes its meta |
| `agents_used` | every agent that produced something, deduplicated |
| `events` | counts by kind (route, plan, agent, review, revision) |
| `review` | `{verdict, score, issues, must_fix}` — `not reviewed` for a plain `ask` |
| `stats` | provider, model, calls, prompt/completion/total tokens, `agents_used` |
| `deliverable` | the finished text, also in `deliverable.md` |

`transcript.jsonl` is append-only and holds every event in order, including tool
calls and their outcome, so a claim in the deliverable can be traced back to the
step that produced it.

8. **Write back** (`memory.learn`). Decisions and next steps in the deliverable
   become facts; each agent appends a private note. The next run starts smarter.

## Budgets and honesty

- `max_agent_calls`, `max_tokens_per_run` and `max_revisions` are enforced inside
  the loop. Hitting a budget fails the run cleanly, on disk, with the reason in
  the deliverable — never a silent half-finish.
- Failures are first-class: a dead provider produces a `failed` run with an
  error transcript, not an exception that kills the process.

## The tool sandbox

`tools.py` resolves every path against the workspace root and raises on escape;
that is a tested security boundary, not a convention. Shell and network are off
unless explicitly enabled, and per-agent allowlists restrict what each agent can
call. Dangerous-by-nature tools (`shell.run`) additionally require
`autonomy: act` in config. Every call is recorded.

## Memory assembly

`memory.build_context` ranks profile documents and facts by keyword overlap with
the task, then fills a character budget. Facts are append-only JSONL; corrections
are separate entries that rank above plain facts so a wrong belief can be
overridden instead of deleted. `journal/` is the audit trail; `memory/agents/` is
what each agent learned.

## Why these choices

- **Files, not a database.** A founder can fix the workplace in a text editor at
  30,000 feet. Diffs are reviewable. Nothing needs a migration.
- **Stdlib only.** The failure mode of agent tooling is dependency rot. This
  workplace should still run in three years, on a machine that has never seen
  pip.
- **Router before planner.** Deterministic routing means the workplace still
  works when the model is down, slow, or expensive, and it makes runs
  reproducible in tests.
