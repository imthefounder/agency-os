# Customising MegHA OS — the safe way

**You can change almost anything here by asking for it in plain English.**
You do not edit code. You do not need to. You describe the change; the workplace
proposes it, shows you exactly what it will touch, waits for your yes, and then — only
then — writes it. And it keeps a log, so you always know what changed and how to undo it.

This file is the guide. The dashboard carries the same guide, plus your running change log.

---

## The one sentence that matters

> **"Enhance the dashboard."** • **"Add an agent that tracks my board deadlines."** •
> **"Change the accent colour to crimson."** • **"Make the memo writer shorter and harder."**

That is the whole interface. You brief it like a person; it does the rest.

---

## The safe loop — every change follows the same five steps

1. **Ask.** Say what you want in your own words. Vagueness is fine; it will ask back.
2. **Preview.** It shows you *what will change and where* — the files, the agents, the
 setting — before touching anything. If you don't understand the preview, say so, and
 it will explain it in plainer language. That is not a stupid question; it is the point.
3. **Decide.** Nothing is written until you approve. Approvals are one-time and bound to
 the exact change you saw — approving *one* edit cannot silently authorise a different one.
4. **Verify.** After the change it runs the health check (`doctor`) and the tests, and tells
 you the result honestly. A failed check is reported as a failure, not buried.
5. **Log it.** The change is written to your change log with the date, what changed, and how
 to reverse it. The log is below.

If any step feels wrong, stop. **Nothing is lost by stopping.**

---

## Why you cannot break it

Four guarantees, and they are structural — not promises:

* **Nothing is ever deleted.** The system archives and compresses. There is no delete
 operation for your work. This is a hard rule, not a preference.
* **Every change is reversible.** Your files are under version control, so any change can be
 rolled back to the previous state.
* **Every run is journalled.** A job leaves a complete record — what each agent was asked,
 what it answered, what it cost. Nothing happens off the record.
* **Nothing goes out without a yes.** Anything that would leave your machine is staged in
 `outbox/pending/` and waits for your explicit approval.

So the worst case of a bad change is: *you see the preview, you don't like it, you say no.*
Or: *it lands, you don't like it, you say "undo that."*
There is no path where you lose work.

---

## What is safe to change, and how to ask

| You want | Say something like | Risk |
|---|---|---|
| Change a colour or the look | "Make the buttons burgundy and keep everything light." | none |
| Add a new specialist | "Add an agent that tracks my HBCU pipeline deadlines." | none |
| Change what an agent cares about | "Make the deal scout focus on climate funds." | none |
| Change how an agent writes | "Make the memo writer blunter and half as long." | none |
| Add a recurring job | "Every Monday at 7am, brief me on the week." | none |
| Re-aim the whole system at a new job | "I've moved to a family office; re-cut my sectors." | low |
| Change which model runs (and cost) | "Use the cheaper model for everything except memos." | low |
| Change the approval rules | "Let it send internal notes without asking." | **think first** |
| Anything that sends, pays, or deletes | — | **never without a preview** |

The dividing line: **changes to how it thinks are free; changes to what it does on its own
are worth a second look.** The preview exists exactly for that second look.

---

## Good prompts, and why they work

* **"Enhance the dashboard."** — it proposes concrete improvements, you pick.
* **"What would you improve about yourself?"** — it audits its own weak spots and lists them.
* **"Add a critic that reviews every deliverable before I see it."** — clear role, clear trigger.
* **"Explain what you changed last time, in plain English."** — it reads its own change log back to you.
* **"Undo the last change."** — it rolls back and says what it restored.

Weak prompts ("make it better") still work — it will simply ask you a question or two first.
That back-and-forth is a feature.

---

## Your change log

The system appends to this automatically, and the dashboard shows it. One line per change:
**date — what changed — how to undo it.** Keep it; it is your memory of the system.

```
Date        What changed                                         How to undo
──────────  ─────────────────────────────────────────────────────  ──────────────────────────
____-__-__  ______________________________________________________  __________________________
____-__-__  ______________________________________________________  __________________________
____-__-__  ______________________________________________________  __________________________
```

---

## If a change goes wrong

1. **Stay calm — nothing is lost.**
2. Say **"undo the last change"** — it rolls back to the previous state.
3. If you'd rather see it yourself, run `python3 megha.py doctor` for a plain-English health
 report, and look at `journal/runs/<id>/transcript.jsonl` for the full record of what
 happened.
4. If it still looks wrong, stop and ask a person. Do not delete files to "clean up" — with
 nothing-ever-deleted in place, deleting is the only way to actually lose something.

---

## The habit that keeps it safe

**One change at a time. Read the preview. Verify after.**

That's it. Small changes, each previewed and each logged, are how a system like this gets
better without anyone breaking anything. The tool is built to reward exactly that habit —
and to make any other habit unnecessary.
