# Make it yours: the ten-minute onboarding

**What this is:** the folder ships with a sample profile — a real person's job —
so the first demo is not blank. Every agent call carries that profile, so until
you replace it, every answer is about somebody else's work. This page is the
replacement, on Windows or on a Mac.

Two ways in, pick one:

- **The double-click launcher** asks the eight questions on the first start and
  never asks again once you have answered them.
- **The terminal** does the same thing with `python3 megha.py init --fresh`.

Either way: the sample moves to `archive/profile-shipped-<date>/` (moved, never
deleted), your answers are written to `profile/*.md` as plain markdown, and you
can edit any of it by hand afterwards.

---

## Windows

1. On the GitHub page click **Code → Download ZIP**, unzip it, open the folder.
2. Double-click **`Start MegHA OS.bat`**.
   - If it says Python is missing: install from python.org and **tick "Add Python
     to PATH"** on the first screen of the installer. Close the window, try again.
3. The window asks the eight questions. Type one short answer each, press Enter.
4. `doctor` runs, the browser opens `http://127.0.0.1:8765`, and the dashboard is
   already yours.
5. Leave the window open while you work. Close it to stop.

## macOS

1. Download the ZIP and unzip it, or `git clone`.
2. **First time only:** right-click **`start-megha.command`** → **Open**, then
   **Open** again. (macOS puts this warning on anything downloaded from a
   browser; clearing it once is enough.)
3. If macOS offers Xcode developer tools, say **no** — the launcher fetches its
   own small Python into the folder instead (about 25 MB, once).
4. The window asks the eight questions. Type one short answer each, press Enter.
5. `doctor` runs, the browser opens `http://127.0.0.1:8765`. Done.
6. If the file will not execute, run it from Terminal instead:

   ```bash
   cd ~/Downloads/agency-os-main    # wherever you unzipped it
   bash start-megha.command
   ```

## Any terminal (Windows, macOS, Linux)

```bash
python3 megha.py init --fresh     # or python / py on Windows
python3 megha.py memory show      # read back what every agent now knows about you
python3 megha.py demo             # the whole team runs, offline, no key
python3 megha.py doctor           # is everything wired?
```

---

## The eight questions — and what good answers look like

Short is fine. One line each. You can edit any answer later in `profile/*.md`.

| Question | Good answer |
|---|---|
| What should the team call you, and what is your one-line role? | "Kris Candler — founder, building an AI back office for Detroit small businesses." |
| What world should every agent already understand? | "Detroit small business, Black Tech Saturdays, local service businesses, AI agents. Customer names: …" |
| How should writing sound coming out of here? | "Plain, direct, Detroit. Short sentences. No corporate filler, no 'as an AI'." |
| What are the 3 outcomes that matter this quarter? | "1) Sign 10 businesses. 2) Ship v5. 3) Stand up the Brotherhood chapter." |
| Who shows up in most of your work? | "Brotherhood Detroit, Black Tech Saturdays, my five biggest clients, my accountant." |
| What must the team NEVER do? | "Never invent a number, quote or person. Never send anything externally without my approval." |
| What do you want this workplace to take off your plate? | "The weekly report, follow-up emails, the list I keep rebuilding." |
| Anything the team gets wrong and should stop doing? | optional — press Enter |

Leave a question blank and it is simply skipped: nothing is invented in its place.

---

## Checking it worked

```bash
python3 megha.py memory show        # should show YOUR profile files, not the sample's
ls profile                          # self.md world.md voice.md goals.md network.md rules.md
ls archive                          # profile-shipped-2026-… — the sample, kept
```

If you want to start over: `python3 megha.py init --fresh` again. The previous
answers move to `archive/`, nothing is deleted.

If the dashboard's welcome wizard ran before you did this (it pre-fills the
sample's answers), anything you changed there is saved as
`profile/<name>.local.md`. Running `init --fresh` moves those into `archive/`
too and writes a clean profile from your answers.

---

## Adding a model key (optional at first)

Everything above works with no key at all — the agents answer in demo mode. For
real output, put **one** key of your own in `.env`:

```bash
cp .env.example .env          # then paste your key after the matching name
python3 megha.py providers    # which of YOUR keys are alive, and where each came from
```

Or use the dashboard's **Settings** page. The key stays in the folder on your
machine; nothing is bundled and nothing is billed by us.
