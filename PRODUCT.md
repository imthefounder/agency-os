# MegHA OS — product

**What it is.** A multi-agent workplace that runs Megan's a16z, Cultural Leadership
Fund, and personal work on her own machine, with her own model keys. Twenty-six to
thirty-nine agents can work one brief at once. Nothing outbound leaves without an
approval ticket.

**Who it is for.** One person: a partner-level operator who already writes briefs in
prose and wants them executed, with the receipt. Not a team tool, not a SaaS account.

**What it must never do.** Ship our keys. Delete her files. Stop on its own. Pretend
it did work it did not do.

## The five surfaces

1. **Command.** Where a brief becomes work. One textarea, three widths (one agent, a
 team, the whole bench), a lane board that fills in as agents answer.
2. **Live.** What is happening now, pushed from the supervisor rather than polled, plus
 what this process costs in memory, threads, and restarts.
3. **Agents and Playbooks.** Who is on staff and what library they can reach for.
 Imported material keeps its provenance.
4. **Runs and Approvals.** The record, and the gate. Every judgement is a code path:
 a staged payload is hashed, and approving spends that one ticket once.
5. **Insights and Settings.** Measured facts about her own usage, and the place she
 pastes her keys, mail, and Telegram bot.

## Standing rules

* Keys live in `.env` next to the launcher, are never committed, and are never echoed
 back to a page or a log. The dashboard shows a masked value and where it came from.
* Retention archives and compresses. It never removes. The interface says so where a
 person would worry about it.
* Offline mode is honest: with no key the workplace says demo mode rather than
 inventing output.
* The dashboard binds to 127.0.0.1 only. There is no remote mode.
