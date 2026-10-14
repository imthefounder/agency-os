# Troubleshooting — MegHA OS

Plain answers to the things that actually go wrong, in the order people hit them.
Every command is real. Nothing here deletes a file.

---

## 0. The thirty-second check

When anything feels wrong, run this first. It tells the truth about your install:

```bash
python3 megha.py doctor
```

Sixteen checks: the roster, the sandbox, the provider, memory, and the test suite. If it
passes, the workplace is wired correctly and the problem is in what you asked for, not the
install. If it fails, it names the failing check — search that phrase below.

---

## 1. "The dashboard won't open"

**Symptom:** you double-clicked the launcher, the window is open, but no browser tab appears.

* Open a browser yourself and go to **http://127.0.0.1:8765** — the default address.
 `127.0.0.1` is *your own machine*; nothing is on the internet. If you paste the address
 into a search bar it will not work; it must be the address bar.
* **8765 is the default, not a fixed address.** If something is already serving on 8765 the
 supervisor takes the next free port instead of failing, and says so in the launcher window
 (`port 8765 was busy - using 8766 instead`). Read the address out of your browser's address
 bar — or out of that line — rather than assuming 8765.
* The dashboard binds to `127.0.0.1` only, on purpose. It is not reachable from a phone or
 another computer, and that is the design, not a fault.

**Symptom:** you want it on a port you choose.

```bash
python3 megha.py serve --port 8766
```

Then use **http://127.0.0.1:8766**. To find and stop a copy you have lost track of, close
the other MegHA OS window, or on Windows: `netstat -ano | findstr :8765`, then
`taskkill /PID <pid> /F`.

---

## 2. "Python not found" / the launcher window flashes and closes

Python is either missing or not on the PATH.

1. Install it from **python.org/downloads**.
2. During the install, **tick "Add Python to PATH"** — this is the step people skip.
3. Close and reopen the launcher.

To confirm: open a terminal and run `python3 --version` (Windows: `python --version`).
If that prints 3.8 or higher, the launcher will work.

---

## 3. "It answers, but the answers are obviously fake"

That is **demo mode**, and it is telling you the truth.

With no model key, the workplace renders the *shape* each agent would produce and labels it
as a demo. It is designed to be inspectable before you pay anyone a cent — not to fool you.

To go live, put one key in `.env`:

```bash
python3 megha.py providers --probe # which of YOUR keys answer right now
python3 megha.py config # what it picked, and what it costs
```

`providers` prints the source next to every lane — `from .env`, `from environment`,
`from agency.json` — so it is always obvious whose key is paying for the call.

---

## 4. "One lane failed and the run stopped"

It should not have. One dead key never takes a run down. A failed agent is recorded as
`agent_failed`, the rest carry on, and the deliverable still lands.

Check what actually failed:

```bash
python3 megha.py runs # recent runs, with tokens and review scores
python3 megha.py runs <run_id> # one run, in full
python3 megha.py stats # token spend, failures, busiest agents
```

`stats["lane_failures"]` names the lanes that did not answer. A retired or out-of-credit key
is the usual cause — swap it in `.env` and re-run. Nothing was lost; the run is on disk.

---

## 5. "A run is taking a long time"

Long is not stuck. A team or swarm run genuinely calls a model once per agent, and a
thirty-agent run is thirty model calls.

* Watch it work: the **Live** surface in the dashboard is pushed from the supervisor, so it
 updates as agents answer rather than on a refresh.
* Fewer agents, faster answer: `--mode team` uses a handful; `--mode swarm` uses many.
* If it is genuinely wedged (no new lines for many minutes), close the window and re-run.
 **Nothing is lost** — a killed run leaves its partial journal behind, and re-running
 writes a new one. It never corrupts the previous.

---

## 6. "I approved something and it didn't send"

Approvals are single-use tickets bound to a **digest of the exact payload**. That is
deliberate: approving *"send this brief to X"* cannot be replayed as *"send anything to
anyone."*

* Approving spends the ticket **once**. A second send needs a second approval.
* If the payload changed even slightly after you approved it, the digest no longer matches
 and the ticket is correctly refused — re-stage and approve again.

```bash
python3 megha.py approvals # what is waiting for a yes
python3 megha.py approve <id> # release it, once
python3 megha.py deny <id> # kill it
```

Staged payloads live in `outbox/pending/<id>.json`. Read one any time; nothing hidden.

---

## 7. "Where did my files go?" — nothing was deleted

**Nothing in this system deletes.** Retention **archives and compresses**; it never
removes.

```bash
python3 megha.py retention # what WOULD be archived, and why nothing is deleted
python3 megha.py retention apply # archive cold runs and staged items now (moves only)
```

Archived material is moved, not destroyed. If something looks missing, it is in
`archive/` or in its run folder under `journal/runs/<id>/`.

---

## 8. "The dashboard shows a key" — it does not

The dashboard shows a **masked** value and **where it came from**. No key is ever echoed
back to a page or a log. A test fails the build if a key ever appears in a tracked file.

If you suspect a key has leaked *outside* the app (pasted into a chat, a screenshot, an
email), rotate it at the provider and paste the new one into `.env`. That is the whole
remedy. `.env` is gitignored and never committed.

---

## 9. "I want to start over, cleanly"

You almost never need to, and you should not delete anything.

* **Re-run the interview** (rewrites your profile, not your runs):
 `python3 megha.py init`
* **Fix one wrong fact** rather than wiping memory — corrections outrank everything else:
 `python3 megha.py memory correct "the right version" --about "what was wrong"`
* **See everything it knows about you** before changing it:
 `python3 megha.py memory show`

If you truly want a fresh workspace, make a **copy of the folder first**, then work in the
copy. Keep the original. Nothing here is precious enough to risk deleting.

---

## 10. Emergency stop

* **Close the launcher window.** That is the whole system; it stops when you close it.
* `python3 megha.py schedule remove` — undo the background 15-minute tick, if you installed it.
* Nothing is scheduled in this repo behind your back, and `schedule remove` reverses it.

---

## 11. "Every agent failed on one run" — are all my keys dead?

`python3 megha.py providers` tells you which lanes *have* a key, and where it came from. It
does not tell you whether the key still works. For that:

```bash
python3 megha.py providers --probe
```

That makes one tiny call per lane and prints `ok` with a latency, or the error. A key can be
present, well-formed, and still be refused—expired, revoked, or out of credit—in which case
every lane fails at once and the run is filed as `failed`. That filing is correct: a run in
which nothing was produced is not a success. The transcript names the status (`HTTP 403` and
the like), so you are never guessing. Fix the key and re-run; nothing was lost.

---

## 12. "The review says unreviewed"

That is not an error, it is the honest answer. The critic either could not be reached at all,
or answered in a shape that could not be read. Rather than print `pass` next to a score of
`0`—a green light from nobody—the run reports `unreviewed` and puts the reason under `issues`.
Re-run it, or point the critic at a lane that is answering. `python3 megha.py runs <run_id>`
shows the whole thing, including which lanes failed.

---

## Where the truth lives

| You want | Look at |
|---|---|
| Everything that happened in one job | `journal/runs/<id>/transcript.jsonl` |
| The finished deliverable | `outbox/` |
| What each agent has learned | `memory/agents/<agent>.jsonl` |
| Your profile, goals, voice, rules | `profile/` |
| What is queued | `python3 megha.py task list` |
| Recurring work | `python3 megha.py jobs list` |
| What it is doing right now | the **Live** surface, or `runtime/heartbeat.json` |

When in doubt: `python3 megha.py doctor`. It will not flatter you; it will tell you the
truth, which is the point.
