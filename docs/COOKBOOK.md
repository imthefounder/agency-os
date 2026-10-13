# Cookbook

Real asks, in the words you would actually use. Everything here works in offline
demo mode, and produces real work with a model key.

## The morning

```bash
python3 agency.py run "Prepare Monday: the three decisions that need me, the
portfolio companies that need a nudge, and the LP update opening."
python3 agency.py ask "Triage my inbox: reply now, reply this week, delegate,
decline politely, ignore — with reasons."
python3 agency.py ask "@briefing-desk Brief me for the 2pm with a founder we
have not met. One screen, mark anything unverified."
```

## Fund work

```bash
python3 agency.py run "Diligence pass on <company>: bottom-up market, the real
competitive set, revenue quality, the three risks that would kill it, and the
reference calls that would change our mind." --mode team

python3 agency.py ask "@memo-writer Draft the one-pager for the IC: headline
first, the bet, why now, evidence both ways, three falsifiable risks."

python3 agency.py ask "@terms-analyst Explain what this term sheet actually does
to our ownership in the next round, in plain English."
```

## Culture and brand

```bash
python3 agency.py run "Take the creator-economy take we have been circling and
turn it into an essay draft in my voice. Specific company, specific number."
python3 agency.py ask "@summit-producer Build the run of show for the summit:
minute by minute, the five seats that must be filled, two questions per table."
python3 agency.py ask "@keynote-prep Draft the panel questions for Thursday —
the ones that would actually get an honest answer."
```

## Mission and pipeline

```bash
python3 agency.py ask "@hbcu-pipeline Build the spring pipeline: every student
with a next step, an owner, and a date. Distinguish outputs from outcomes."
python3 agency.py ask "@board-briefer Prep me for the HBCUvc board meeting:
what changed since last time, what I owe them, the one hard question."
```

## The critic, on purpose

```bash
python3 agency.py ask "@critic Attack this draft. What is unsourced, what is
assumed, what would embarrass me if it shipped."
```

## Operating rhythms

```bash
python3 agency.py task add "Draft the reply to the founder who asked for an intro" --priority 1
python3 agency.py task list
python3 agency.py jobs add monday-brief --goal "Prepare Monday: decisions,
nudges, LP draft." --agent chief-of-staff --every 168
python3 agency.py jobs due          # put this in Task Scheduler / cron
```

## Extending

```bash
python3 agency.py hire grants-scout --role "finds and tracks grants" \
  --sector mission --topics "grants, rfp, eligibility, deadlines"
python3 agency.py memory remember "The fund donates all fees and carry." \
  --source "public fund materials"
python3 agency.py memory correct "CLF co-invests globally, not only in the US." \
  --about "investment geography"
```

## Scripting it

Every command returns JSON with `--json`, so another program can drive the
workforce:

```bash
python3 agency.py run "Write the weekly note." --mode single --quiet --json \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['deliverable'])"
```
