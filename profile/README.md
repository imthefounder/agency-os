# The profile folder: the part that makes this workplace hers

Plain markdown. No database. Everything an agent "knows" starts in these files,
and each one is short enough to read on a phone.

| File | What it holds | Who edits it |
|---|---|---|
| `self.md` | Who she is, what she is accountable for, career, boards, published work | her |
| `world.md` | The industry context every agent must already hold | her |
| `voice.md` | How anything written here should sound (and never sound) | her |
| `goals.md` | The live quarter: outcomes, anti-goals, what always outranks | her |
| `network.md` | The people graph, with "public figure" vs. "relationship" kept honest | her |
| `rules.md` | Hard rules that override agent initiative | her |
| `corrections.md` | Fixes to the record — these outrank everything above | her |
| `facts.jsonl` | Atomic sourced facts agents write back as they work | agents + her |

## How it is used

Every agent call is assembled as:

1. the agent's own instructions (in `agents/*.md`),
2. **this profile** (truncated to the memory budget, most relevant first),
3. any matching playbook from `skills/`,
4. the tools that agent is allowed to use,
5. the task itself.

So the way to make the whole workforce smarter is to edit a markdown file — not
to retrain anything.

## Commands

```bash
python3 agency.py memory show                      # read what is known
python3 agency.py memory search "lp update"        # what do we know about this
python3 agency.py memory remember "fact" --source "where it came from"
python3 agency.py memory correct "the right version" --about "what was wrong"
python3 agency.py facts                            # every recorded fact
python3 agency.py init                             # re-run the interview
```
