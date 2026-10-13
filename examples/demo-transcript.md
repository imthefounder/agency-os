# What an offline demo run looks like

This is the shape of `python3 agency.py demo` with no API key configured. The
offline model never invents content — it renders the structure each agent would
produce, so you can inspect the machine before spending anything.

```
Agency OS demo
provider: offline | roster: 28 agents | skills: 12

-> router picked chief-of-staff (topic match: brief, monday, week)
-> plan executed
   portfolio-ops <- the companies that need a nudge this week
   lp-relations <- the LP update opening
   nonprofit-partners <- partner commitments due
   run 20261013-031104-prepare-monday-the-three-things
   [ok] deliverable -> outbox/20261013-031104-prepare-monday-the-three-things.md
```

Each agent's artifact arrives in the structure it owns ("WHERE WE STAND —",
"THE MISSION LEDGER —", "WHO / WHY NOW —"), and the deliverable header records
the review verdict, the run id and the transcript path:

```
> Produced by Agency OS — run `20261013-031104-prepare-monday-...`
> review: pass (score 7/10)
> raw transcript: journal/runs/20261013-031104-.../transcript.jsonl
```

Add one API key and the same command returns drafted content in those same
structures — same routing, same review, same transcript.
