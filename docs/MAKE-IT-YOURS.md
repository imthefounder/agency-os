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

## Your model key: a DeepSeek walkthrough

Everything above works with no key at all — the agents answer in demo mode. The
moment you want real answers, add **one** key. DeepSeek is the cheapest way in;
the same pattern works for any provider (the names are in `.env.example`).

### 1. Get the key (2 minutes, browser)

1. Open **https://platform.deepseek.com** and sign in (email or Google).
2. Left sidebar → **API keys** → **Create new API key**. Name it something like
   `brotherhood`.
3. **Copy it now** — the key starts with `sk-` and DeepSeek shows it once. If
   you lose it, delete it and create another.
4. Add credit: **Billing → Top up**. DeepSeek is prepaid — you spend from that
   balance, and the per-million-token prices are on the pricing page linked
   there.

### 2. Give it to MegHA OS — pick one of three ways

**A. The terminal wizard (picks DeepSeek first):**

```bash
python3 megha.py keys
```

It prints one line per provider, `deepseek` is the first. Paste the key, press
Enter, then press Enter through the rest. Keys are read with no echo and written
to `.env` in the folder — never to a prompt, a log or git.

**B. By hand in `.env`:**

```bash
cp .env.example .env          # skip if .env already exists
```

Open `.env` in any editor and put the key on one line:

```
DEEPSEEK_API_KEY=sk-your-key-here
```

(It is already at the top of `.env.example`, just commented out with `#`.)

**C. The dashboard:** open the dashboard → **Settings** → **Your model keys** →
paste into the `DEEPSEEK_API_KEY` box → save. It writes the same `.env` line.

Windows note: if `python3` is not a command on your PC, use `python` or
`py` instead — or just double-click `Start MegHA OS.bat` and answer
yes to "Add your model keys now?" when it asks at the end of the interview.

### 3. Check it — and see what it wired up

```bash
python3 megha.py config            # provider deepseek | model deepseek-chat | key_present True
python3 megha.py providers --probe # one tiny real call per lane: live or dead, and why
python3 megha.py ask "Say hello in one line, so I know the key works"
```

- `config` shows `provider deepseek`, `base_url https://api.deepseek.com/v1`,
  `model deepseek-chat`, `key_present True`.
- `providers --probe` on a bad key prints
  `dead ... HTTP 401 ... your api key ... is invalid` — that is how you know it
  was read and rejected, not missing.
- `ask` returns a real answer instead of `[OFFLINE DEMO]`.

Then run the whole team for real:

```bash
python3 megha.py demo              # or: python3 megha.py team "what I need this week"
```

### Changing the model

The default for DeepSeek is `deepseek-chat`. To switch to the reasoning model
(or any other model name), open **`agency.json`** in the folder and change one
line:

```
"model": "deepseek-reasoner",
```

(`"provider": "deepseek"` in the same file pins DeepSeek even when other keys
are present.) Then run `python3 megha.py config` to confirm. `AGENCY_MODEL` set
as a real environment variable works too, but a line in `.env` does not — the
`.env` file is read for keys and service passwords, not for these settings.

### The rules the folder enforces for you

- `.env` is gitignored; `doctor` fails if a key ever shows up in a tracked file.
- `providers` never prints a key — only `sk-abc...9876` and which file it came from.
- Add a second provider's key and it becomes a fallback lane: if one key dies
  mid-run, the workforce walks to the next live one.
- Nothing is billed by us: you pay DeepSeek directly, from your own account.
