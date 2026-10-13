# Quickstart, in the order that works

```bash
# 1. See it work before configuring anything
python3 agency.py demo

# 2. Check your environment (14 checks, no network needed)
python3 agency.py doctor

# 3. Meet the workforce
python3 agency.py agents

# 4. Make it yours: the interview writes your profile
python3 agency.py init

# 5. One small task, one agent
python3 agency.py ask "Triage my inbox: reply now, this week, delegate, decline."

# 6. A real goal, the whole team
python3 agency.py run "Prepare Monday: decisions needed, portfolio nudges, LP draft."

# 7. Add a key and the demo becomes real work
cp .env.example .env      # put ONE key in
python3 agency.py config  # confirm it picked it up
python3 agency.py run "Prepare Monday: decisions needed, portfolio nudges, LP draft."

# 8. The dashboard
python3 agency.py serve
```

## Where things land

- Deliverables: `outbox/`
- Transcripts and reviews: `journal/runs/<run_id>/`
- What it learned: `memory/agents/<agent>.jsonl`
- What it knows about you: `profile/`

## The first week

- **Day 1:** run `init`. The quality of every future answer is set here.
- **Day 2:** use `ask` for ten small things. Correct anything wrong with
  `memory remember` and `memory correct`.
- **Day 3:** queue a week of work with `task add`, then `jobs add` anything
  that repeats.
- **Day 4:** read two transcripts. The log tells you which playbook to improve.
- **Day 5:** edit `profile/goals.md` to this quarter's real outcomes. Every
  agent re-aims.

The workplace is as good as the profile. There is no other configuration.
