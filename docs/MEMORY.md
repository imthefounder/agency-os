# Memory: how a markdown file becomes judgement

Memory is the whole reason a workplace beats a chatbot. It has three layers, all
plain text.

## 1. The profile (`profile/`)

Seven documents plus a fact list. `memory.build_context` reads all of them,
ranks them against the task, and fills a character budget so a long profile can
never swamp a prompt.

| File | Ranked first when |
|---|---|
| `self.md` | the task is about her, her role, her history |
| `world.md` | the task touches the industry, the fund, the mission |
| `voice.md` | anything will be written or sent |
| `goals.md` | anything needs prioritising |
| `network.md` | a person, an intro or a board is involved |
| `rules.md` | always — hard rules are short and non-negotiable |
| `corrections.md` | always, and above everything else |

## 2. Facts (`profile/facts.jsonl`)

One JSON object per line: `{"ts", "fact", "source", "tags", "agent"}`. Facts
arrive two ways — you write them (`memory remember`), or agents write them back
after a run (`memory.learn` reads decisions and next steps out of the
deliverable). Duplicates are rejected by content hash, so re-running a job does
not inflate memory.

## 3. Agent notes (`memory/agents/<agent>.jsonl`)

Each agent keeps a private journal of what it learned doing its job — the format
that worked, the objection that keeps coming up, the name that mattered. Those
notes are injected back into that agent's next prompt, so the tenth LP update is
better than the first.

## Corrections outrank facts

```bash
python3 agency.py memory correct "CLF co-invests globally, not only in the US." \
  --about "investment geography"
```

A correction is appended as a fact prefixed `CORRECTION` and mirrored into
`profile/corrections.md`, and the ranker puts it above any conflicting plain
fact. Nothing is edited or deleted — the history of what was believed stays
readable, which is what makes the record trustworthy.

## Retrieval

There is no embedding model and no vector database. Ranking is keyword overlap
with the task, boosted for shorter documents, corrected entries, and recency.
It is deliberately dumb: it can be explained to a person in one sentence, and it
never silently retrieves something unrelated. When you outgrow it, the retrieval
function is one method in `kernel/memory.py`.

## What memory never does

- It never invents a fact. Agents may only write back things that appeared in
  the work.
- It never publishes. Every external document ends with a `READY FOR APPROVAL`
  line and an `UNVERIFIED:` list.
- It never confuses a public profile with a relationship — see `network.md`.
