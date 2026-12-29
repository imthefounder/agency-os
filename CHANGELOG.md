## 1.8.9 - a clean library, and playbooks for real life

* **Every trace of the former company is out of the playbooks.** 50-odd imported
  skills and agent files were written around one private business - its product,
  its market, its metrics and its brand names. They are now generic playbooks:
  strategy, fundraising, sales, legal, finance, data and engineering guidance drawn
  from public knowledge, with no company, product, metric or person from the
  original.
* **Eight method-specific skills removed** (`market-making`, `algorithmic-trading`,
  `hft-optimization`, `ethical-market-maker`, `global-metadata-synergy`,
  `chat-intelligence`, `book-insight-engines`, `evolution-ops`) - they described a
  proprietary design rather than a general practice.
* **Five imported agent roles rewritten** as general officers: chief marketing
  officer, legal and IP advisor, technical co-founder, memory chronicler (was
  `genesis-memory-agent`) and a partnerships/community lead.
* **24 new playbooks** for the people this repo is given to: pricing, cash flow
  forecasting, customer interviews, proposals and quotes, invoicing and
  collections, hiring a first employee, sales follow-up, local marketing,
  bookkeeping; grant proposals, community fundraisers, non-profit board basics,
  volunteer recruiting, donor stewardship, programme impact measurement;
  professional email templates, meeting notes to actions, negotiation basics,
  weekly time blocking, resume and interview preparation; a personal budget and
  debt plan, a home maintenance calendar, a family emergency plan and a weekly
  meal plan on a budget.
* `CHANGELOG.md` and `docs/MAKE-IT-YOURS.md` scrubbed of private references;
  the import docstring no longer names a local folder.
* Verified: 192 playbooks load, 66 agents on the roster, tests green.

## 1.8.8 - the first run is yours, not the sample's

* **`megha.py init --fresh` replaces the sample profile instead of sitting next to it.**
  Every agent call carries `profile/*.md`, so a folder that ships a sample profile - a
  real person's job - answered every prompt about somebody else even after `init` ran:
  the interview wrote `self.local.md` and memory read both. `--fresh` moves
  `self.md`, `world.md`, `voice.md`, `goals.md`, `network.md`, `rules.md`,
  `corrections.md` and `facts.jsonl` to `archive/profile-shipped-<stamp>/` (moved,
  never deleted), then interviews with *hints* instead of the sample's answers, and
  writes yours in their place.
* **`profile/.owner.json` marks the takeover**, and `profile/.sample.json` marks the
  folder that still carries the sample. `init --fresh --if-needed` does nothing once
  claimed, so a launcher can run it on every start.
* **Both double-click launchers now ask on the first run.** They used to check for
  `profile/self.md`, which ships in the repo, so the interview never ran for anybody.
  Now `Start MegHA OS.bat` and `start-megha.command` run `init --fresh --if-needed`
  before `doctor`: eight questions, the sample archived, then the dashboard.
* **Memory stops double-reading an overridden file.** When `profile/<key>.local.md`
  exists, `profile/<key>.md` is skipped, so the wizard's edits outrank the shipped
  text instead of sharing the prompt with it.
* **Skipping every question changes nothing.** Pressing enter through the whole
  fresh interview used to leave a blank profile and the sample in archive/; now it
  leaves the folder exactly as it was and the next start asks again.
* **The DeepSeek walkthrough** - docs/MAKE-IT-YOURS.md, README and START-HERE.txt now
  show how to get a key (platform.deepseek.com -> API keys -> Create new API key), where
  to paste it (`megha.py keys`, `.env`, or dashboard Settings), and how to prove it
  works (`config`, `providers --probe`, `ask`).
* **`.env.example` no longer misleads.** It listed AGENCY_PROVIDER, AGENCY_MODEL,
  AGENCY_ALLOW_SHELL and friends under `.env`; config only reads those from
  `agency.json` (or a real environment variable), so the section now says so. Model
  change = `"model"` in agency.json.
* `tests/test_claim.py`: the archive is moved not deleted, the sample facts leave the
  prompt, `--if-needed` is a no-op the second time, and memory reads one file per key.

﻿## 1.8.7 - QuickBooks, with the four values it actually needs

* **A QuickBooks card in Settings.** Intuit does not issue "an API key": a QuickBooks
  Online app has a client id and secret, a realm (company) id, and a refresh token.
  A single key box would have been a comforting lie, so the card takes all four, writes
  them to `.env` on this machine and only ever reads them back masked.
* **Test connection is a real check.** It exchanges the refresh token at Intuit's token
  endpoint and reports what came back. With credentials missing it says which, rather
  than claiming a connection that has never been made.
* **The Services key box is not dead.** The catalogue already listed QuickBooks with a
  single key field; that box now writes the refresh token and the card reads either
  name, so pasting in either place does something.
* **`skills/quickbooks-bookkeeping.md`** - what the connected lane is for: matching
  receipts to transactions, a sales-tax working paper, the month-end checklist, and the
  rule that nothing is posted to the books without the approval gate.
* `tests/test_quickbooks.py` (6): state, masked reads, unknown-name refusal, the dash
  that clears, and a missing-credentials test that never touches the network.

Verified: 468 tests OK (1 skipped); doctor 16/16.

## 1.8.6 - the launcher that could not find Python, and a clean start

* **The Windows launcher finds a Python that PATH hides.** A Microsoft Store
  Python installs `python.exe` behind `WindowsApps`, and that folder is missing
  from plenty of machines' PATH - so "python works when I type it" and "the
  launcher says install Python" were both true on the same PC. The launcher now
  puts the known locations on PATH itself, after everything already there, probes
  `python`, `python3` and `py` by version, and uses the one that answered for
  everything below (`%MEGHA_PY%`). Nothing is installed and nothing is downloaded.
* **The welcome screen carried material that was never this workspace's.** The
  corrections question renders `profile/corrections.md` verbatim, and
  `profile/facts.jsonl` feeds the memory page; both had picked up notes about a
  private company while the workplace was being built. That material is out of the
  profile, the agent notes, the run receipts, the agent cards and this changelog.
  Every fact belonging to this workspace is untouched.
* **The wizard tests no longer depend on the machine running them.** The temp
  workspace was copying `profile/.setup.json` and `profile/*.local.md`, which are
  this machine's own state and are gitignored - a fresh clone has neither. Finishing
  the welcome screen once turned `test_finishing_is_what_stops_it_appearing_again`
  red on every later run, and editing an answer would have done the same to the
  pre-fill test. The copy now arrives unfinished, as a clone does.

## 1.8.5 - the welcome screen

The interview existed only in the terminal, and on a machine that shipped with a
profile it never ran: `init` skips a question whose file already exists, and the
folder arrives with `profile/self.md` written. So the first thing Megan saw was a
dashboard that already claimed to know her, with no welcome, no questions, and no
sign of where a key goes. The keys had a UI - the profile did not.

* **`#/welcome` - the wizard.** Four steps: what this is, the eight questions
  (pre-filled from the files in the folder, hers to keep or replace), one model key,
  and where things are. First run opens it automatically; the rail button brings it
  back any time.
* **It never overwrites her file.** An answer she changes is written as
  `profile/<key>.local.md` next to the original, and the fact store gains one line.
  An answer she leaves alone writes nothing at all.
* **A refused payload writes nothing.** Any unknown question key fails the whole
  request with 400, and the valid half is not left on disk behind it.
* **Keys reuse the audited path.** The key step posts to the same `/api/settings`
  route as the Settings page: written to the local `.env`, only ever read back
  masked. The wizard adds no new way to write a secret.
* **Route: `GET /api/setup`** (questions with what each file says now, model keys
  with presence only, lanes, version), **`POST /api/setup/answer`**,
  **`POST /api/setup/finish`** - which writes `profile/.setup.json`, the marker that
  stops the wizard appearing again. An unreadable marker counts as unfinished: a
  form she can skip beats a silence.
* **One more question**, `hopes` - what she wants this to take off her plate. The
  CLI interview and the wizard read the same list, so they can never drift.
* **`tests/test_setup.py`** (16 tests) proves the path end to end: pre-filled from
  the shipped profile, a changed answer lands in `.local.md` while `self.md` stays
  byte-identical, an unchanged answer writes nothing, an unknown key writes nothing,
  the marker is what stops the nag, and a key value can never come back out.
* **The rail test got stricter**: a page may live in a companion script (the wizard
  does), so the wiring test now reads every script the page ships - and fails if one
  is referenced and missing. Its asset regex no longer silently matches nothing on a
  `?v=` query string, which is how it stopped checking the second script.
* **Installing**: the README leads with the two-step download, and `START-HERE.txt`
  at the root says the same thing in the folder itself.

Verified: `doctor` 16/16; full suite 460 tests, 0 failures; the wizard driven end to
end over HTTP (setup state, pre-filled form, changed answer, refused payload, assets
served, finish marker).

## 1.8.4 - why it asked for Xcode

* **A Mac with no Python now gets one, quietly.** Apple's `/usr/bin/python3` is a stub
  whose only job is to offer a 2 GB Xcode command line tools download. `command -v
  python3` *succeeds* against it, so the launcher printed "starting your workplace..."
  and then died inside Apple's installer with a dialog about developer tools. The
  launcher now asks the interpreter for its version instead of asking the filesystem
  for its name, because a stub has no version. If nothing answers, it fetches a private
  CPython 3.12 - about 25 MB - into `runtime/` in this folder: no installer, no admin
  password, no Xcode, and no Gatekeeper dialog, since curl downloads are not
  quarantined. It happens once and is reused from then on.
* **A real Python is found first.** `/usr/local/bin` and `/opt/homebrew/bin` go in front
  of Apple's stub on PATH, so a python.org or Homebrew Python is used when one exists.
* **The Windows launcher had the same latent bug.** The Microsoft Store's `python.exe`
  is an alias that answers `where python` and cannot run anything. It now asks for the
  version too, and names the aliases to switch off in Settings.
* **Nothing is deleted.** A previous `runtime/` is moved to `runtime.old` rather than
  removed, and an interrupted download lands in `runtime.tmp` so it can never be
  mistaken for a working one (`set -o pipefail` makes a truncated curl a failure).
* **Tests** - `tests/test_launchers.py`, 5 new: the version is settled before the
  launcher says it is starting, Apple's stub never wins on PATH, the fetch path and
  both architectures are pinned, the tar options stay inside bsdtar's reach, `runtime/`
  stays out of git, and a half download cannot look whole. The stub check is exercised
  against a fake Apple stub that `command -v` accepts and the probe rejects.
* **README** answers the Xcode offer in one line: decline it.

Verified: `doctor` 16/16; full suite 444 tests, 0 failures (1 skipped on Windows - it
asserts the POSIX mode bit on disk).

## 1.8.3 - the file she could not open

* **`start-megha.command` was committed without its executable bit.** Mode 100644 since
  it was written, so on macOS a double-click answered "could not be executed because you
  do not have appropriate privileges" - on the first thing anyone touches, in a file the
  README tells them to double-click. The mode is 100755 now, so a clone or a zip download
  arrives runnable. `megha.py` and `agency.py` are executable too, so `./megha.py doctor`
  works the way their shebang promises.
* **The README no longer dead-ends.** If a download ever strips the bit again, it gives
  the two ways back: `bash start-megha.command`, which needs no permissions at all and is
  the one to read out over the phone, or `chmod +x start-megha.command` once.
* **`tests/test_launchers.py` is the new tripwire.** It checks the exec bit is in git,
  that `start-megha.command` and the Python entry points carry no CRLF (a CRLF shebang is
  a "bad interpreter" with no hint about why), that the launcher runs from its own folder
  whichever directory the Finder hands it, that a Mac without Python gets a sentence and a
  python.org link rather than a stack trace, and that the shell can parse it.

Verified: `doctor` 16/16; `tests/test_launchers.py` - 10 tests, 0 failures, 1 skipped on
Windows (it asserts the POSIX mode bit on disk, which Windows does not have).

## 1.8.2 - the controls that did nothing, and the claims that were not true

* **"Whole bench" moved nothing.** The three shapes above the job box - One agent, A team,
  Whole bench - only recoloured themselves. The Agents box sat at 36 whichever you picked,
  so the button that reads as "use everyone" did not use everyone. Each shape now writes
  its own number (1, the width this workplace is set to, or the whole bench) and the note
  under the box says which one you are looking at.
* **The number was labelled a ceiling and was a default.** `max_parallel` is the width a
  run *starts* at; what the machine will actually carry is computed from its cores. The
  Command tab read the setting as the machine's limit and told her "your machine allows up
  to 36 agents at once" on a box that carries 62. Both numbers are on the wire now
  (`ceiling` and `roster` on `/api/insights`), and the note reads "Whole bench: 62 of the
  66 agents go on this job at once ... this machine carries 62 in one run, so that is as
  wide as the box will go". The Settings field that called itself "Agents at once
  (ceiling)" is now "Agents at once (default)".
* **"Write files" now says what it does.** It was a bare checkbox with no context around
  it. It carries its own answer: writes land in this workplace folder, a folder outside it
  needs your `--write` grant first, and nothing is ever deleted.
* **The Leverage tab denied two capabilities it has.** "It will not browse the open web on
  its own, and it will not reach outside its own folder" was written before `megha.py web`
  and `megha.py access grant` existed. The tab now carries *What it can reach* - this
  folder, the open web (keyless search off DuckDuckGo and the machine's own browser, or
  provider-ranked with a key), and any folder she hands over, read-only unless she adds
  `--write`. *What it will not do* keeps the parts that are true, including the one that
  matters most: it cannot grant itself a folder.
* **Consent she cannot see is not consent.** Settings gained *What it can reach*: the
  granted folders, the network switch, and the exact command to add or revoke one. It is
  read-only on purpose - if the page could grant a folder, an agent could ask the page to.
  Verified end to end: read refused, granted, read allowed, write refused on a read-only
  grant, allowed after `--write`, revoked, refused again.
* **`--mode swarm` did not exist.** The README, the troubleshooting page and the dashboard
  all printed `run "..." --mode swarm --team-size 36`; argparse accepted neither `swarm`
  nor `--team-size`. Both work now, and a new test walks the twelve commands the Leverage
  tab prints against the parser itself, so a documented command that cannot run fails the
  suite instead of failing her.
* **The Help panel said "Customise", and remembered its own address.** It is Customize,
  and the address is now the one you are actually reading it on: the supervisor steps up
  to the next free port when 8765 is taken, which is exactly why a remembered 8765 is
  wrong on the machine where she opens the troubleshooting page.
  `docs/TROUBLESHOOTING.md` says the same instead of claiming 8765 is "exactly that
  address".
* **A stale dashboard can no longer be served.** The extras assets moved to
  `?v=20261014d`.

Verified: `python3 megha.py test` - 429 tests, 0 failures; `doctor` 16/16.

## 1.8.1 - three pages the owner no longer wanted, and the links that pointed at them

* **Three pages the owner no longer wanted were removed:** a company analysis page, the
  install letter, and a note on getting the most out of the workspace. All three are
  still in git history (`32328e4` and earlier) if any is ever wanted back. They were his
  files, removed on purpose, so this entry is the record that it happened, not a complaint.

Verified: `python3 megha.py test` - 418 tests, 0 failures; `doctor` 16/16.

## 1.8.0 - it can look things up, and it can search everything it knows

* **`megha.py web`** — search and read, with two ways in on purpose. A wired
  search key gives provider-ranked results; with no key at all the search falls
  back to DuckDuckGo over a plain POST and then to the machine's own Chrome or
  Edge, so "she can search" does not depend on buying anything. `web check` says
  what is available before you need it, `web search "..."` returns results and
  `web browse https://...` renders one page to text. The HTML-to-text converter
  is stdlib-only — no parser dependency — and it drops `script`, `style` and
  `noscript` before it counts characters, so a rendered page reads as the page
  and not as its JavaScript.
* **The keyless search was returning other people's answers, and now it does
  not.** Tested live on the first three queries it was given, it produced a
  K-pop singer for a person's name and Merriam-Webster's definition of
  "cultural" for a three-word organisation name — real results pages, from the
  wrong question. Two causes, fixed together: Bing served this host English pages
  whose title echoed the full query and whose results answered only its first
  word, and nothing was checking that the hits had anything to do with the ask.
  DuckDuckGo's HTML endpoint now leads (a plain POST, direct unwrapped URLs, no
  browser involved), Bing stays the fallback, and every hit has to share at least
  half the query's real words with its title, snippet or address before it is
  reported. An engine that returns nothing usable is abandoned; if every one
  does, `web search` names them and says what each of them did, instead of
  quoting a page that answered something else. `web check` is blunt about the
  floor: with no key the search is best-effort, because these endpoints rate-limit
  automated queries, and a key is what makes it reliable — while `web browse`
  reads any page whose address you already have, key or no key. A test class
  asserts the filter directly, including the shape of the two live queries that
  exposed it.
* **`megha.py brain`** — one query against everything the workplace knows:
  memory facts, the vault, her profile, the playbooks and the roster, merged into
  one ranked list where **every hit is labelled with where it came from**. A
  claim she reads back can always be traced to the note, the fact or the playbook
  that produced it. Weighting is deliberate — a recorded fact outranks a vault
  page, which outranks a playbook, which outranks a roster entry — because the
  question "what do I know about X" is answered by evidence, not by proximity.
* **Nine more specialists, and fifty-one more playbooks.** `import_gstack.py`
  brings Garry Tan's `gstack` (MIT) across as full members of staff: the
  office-hours strategist, engineering manager, code reviewer, QA lead, design
  reviewer, security officer, release engineer, benchmarker and investigator.
  Each is wired to the kernel tool that makes the title real — the QA lead gets
  `web.browse`, the reviewer gets `fs.read` — and each one's playbook is the
  procedure it runs. The import is idempotent: a second run rewrites the same
  files and never duplicates a name. Roster **57 → 66**, playbooks **141 → 192**.
* **`"allow_network"` is now on in the shipped `agency.json`**, because search
  and fetch were the one thing the workplace could not do without it. Sending is
  a separate gate and stays shut: `mail.send`, `slack.post`, `telegram.send` and
  `http.post` still require an approval ticket. The README said the switch was
  off; it now describes what the code actually does.
* **The dashboard stops looking generated.** The crimson stripe down the left
  edge of every tip, verdict, card and blockquote — the most recognisable tell of
  a machine-built page — is gone. A state now reads as a filled dot beside its
  label plus the word itself, which survives being printed in black and white;
  verdicts are set in the serif face against a tinted panel; cards lift on hover
  instead of announcing themselves with a bar.
* **The version finally matches the change log.** `kernel/__init__.py` said
  `1.2.0` while this file was at `1.7.1`, so `megha.py --version` had been
  under-reporting by five releases. Both read `1.8.0` now.
* **And the doctor count matches the doctor.** `doctor` prints **16** checks and
  says "all 16 checks passed"; the README, the Makefile and the 1.7.1 entry below
  all said 15. They say 16. This is the third time this particular number has
  drifted, which is the point: a count that lives in four files will drift, so
  the only fix that holds is the one where the number is read off the check list
  rather than retyped.

* **A wall of agents is capped by the host, in the plan as well as at runtime.**
  `plan(mode="swarm")` capped the seats at 64 whatever the machine was, so on an
  8-core host it promised 64 seats against a `host_ceiling()` of 62 — the test
  that holds that promise failed, and the test was right. The plan now reads the
  host ceiling, so what the plan promises and what the run reports are the same
  number.
* **The shipped vault starts at zero broken links again.** `vault/index.md` linked
  the reader's guide while the working tree no longer carried the page, so the
  first thing the vault test does — measure the vault that ships — failed with
  `[('index.md', 'getting-the-most-out-of-megha')]`. The page is back and the link
  resolves. The test that caught it stays exactly as it is: a knowledge base you
  cannot walk from its index is not a knowledge base.

Verified: `python3 megha.py test` — **418 tests, 0 failures** (825s); `doctor` 16/16.

## 1.7.1 - access grants, and a roster count that finally tells the truth

* **`megha.py access`** — until now an agent could only touch files inside the
  workplace root, which made "read the thing on my laptop" impossible to grant
  and impossible to reason about. Each path outside the root is now granted
  explicitly, read-only by default, read-write with `--write`, listed with
  `access list` and taken back with `access revoke`. Two properties are enforced,
  not merely intended: **a read grant does not permit writes**, and a path that
  escapes the granted root is refused even when the grant is read-write. It is
  documented in the README, which a test now insists on: every command in the
  CLI must appear there (`test_readme_documents_every_cli_command` caught this
  one as missing).
* **The roster count finally tells the truth.** The README claimed a workforce of
  42; `agents/` held 60 markdown files and the roster loaded 57. The three
  surfaces had been quoting different eras of the same file. Now: **57 agents**
  (a 29-agent curated core plus 28 imported), **141 playbooks**, and the README
  says so wherever it says anything.
* **The shipped vault no longer carries the company research pages.** Six of them
  left the vault — they remain in this repository's history, nothing was
  destroyed — and the guide for the reader is restored and linked from
  `vault/index.md`, so the vault that ships still starts at **zero orphans**
  (`test_the_workspace_vault_is_healthy`).
* **`doctor` prints 15 checks.** The README said 16, the Makefile said 14. Both
  now say 15.

Verified: `python3 megha.py test` — **412 tests, 0 failures**; `doctor` 15/15.

## 1.7.0 - a guide worth reading, and an importer that produces real staff

* **`[[getting-the-most-out-of-megha]]`** - a page written for the person holding the
  keyboard: the anatomy of a brief that actually works (with the weak and strong version
  of the same ask side by side), every command worth memorising, ten briefs to steal and
  adapt, where it earns its keep personally and professionally, and an honest list of what
  it will not do. Every command and every agent name on it was run before it was written -
  there are no aspirational examples. It is linked from the vault index, because a page
  nothing links to is a page that is never found.
* **Imported skills now arrive as full members of staff.** `convert_skill()` wrote a
  four-field frontmatter - name, description, triggers, imported_from - where
  `convert_doc()` wrote a complete one. So every imported *skill* landed as an agent with
  no `role:` and no `topics:`, `doctor` reported "missing required field" on it, and the
  roster printed it as an anonymous specialist. Since importing her own libraries is the
  point of the tool, this was the first thing she would have hit. The emitter now derives
  role, tier, sector, topics, tools, emoji and kpis from the skill itself.
* **Hooks are no longer imported as staff.** A `HOOK.md` is lifecycle glue that runs at
  bootstrap, not a colleague. Importing one produced a duplicate roster entry under a real
  agent's name, with a role that described a hook. `hooks/` directories and `HOOK.md`
  files are now skipped outright.
* **`tier: reference`** - imported documents that are not people (a README, a strategy
  doc, a narrow framework note) can be marked as reference. They stay on disk and stay
  readable, and they leave the roster and the routing table. Nothing is deleted to achieve
  this; the file simply stops claiming to be a member of staff.
* **The roster reads like a team.** Twelve entries no longer say "imported specialist";
  each carries a real one-line role drawn from what it actually does.
* **`doctor` is 16/16 again**, and the roster-count invariant in the tests now mirrors the
  reference rule instead of counting files that were never loadable as agents.

# Changelog

## 1.6.1 - archive, so nothing has to be deleted

* **An archive control on Pages and Runs.** There is no delete in this workplace, and there
  should not be - a save is an append with a tidy name. But some things should not sit in front
  of the reader either, and some things should not ship. Archiving is what takes their place: the
  item leaves the list and leaves the shipped workspace, and moves to `archive/pages/` or
  `archive/runs/`, where it stays on disk and stays readable. The confirmation says what will
  happen before it happens, and the answer says what happened after - *"Nothing was deleted. It
  moved to <path> and is still readable."* A name clash keeps both versions rather than choosing.
* **`POST /api/archive`** backs it, taking `{kind: "page"|"run", path|id}`. It reuses the same
  path guard as editing: a page must resolve inside the workplace and inside a writing folder, a
  run id must be a folder name and never a path. Anything else is refused without moving
  anything.
* **The shipped workspace is now the curated one.** 22 scratch files that had been committed to
  `journal/` - test-output dumps like `final_suite.txt` and `touched.txt`, referenced by no code
  - are untracked (`git rm --cached`; every file is still on disk). `journal/*.txt`,
  `journal/archive/`, `archive/pages/` and `archive/runs/` are now ignored, so runtime output
  cannot re-enter the shipped tree. What ships is the code and the vault; what stays local is
  runs, outbox, archives and keys.

## 1.6.0 - the brief opens with the vision

* **New playbook: `skills/company-discovery-prep.md`.** Left alone, a run produced a screening
  memo - opening on the largest exposure, labelled 'not forwardable'. A discovery brief is a
  different document: it uses the company's own category language, leads with the vision and the
  fit, and carries diligence as a preparation list. The playbook encodes that posture and the
  structure that follows from it.
* **A positioning page** - the positioning of record for that fundraise. It has since
  been removed from the workspace.

Tests: `tests/test_tool_contract.py` (10) covers the result contract and the strip.
* **The vault is named in every prompt.** Agents were answering "there is nothing
  on file about this company" while the material sat in `vault/notes/` two
  directories away, because nothing ever told them the vault existed. Every
  agent's memory block now ends with the page list and one instruction: read a
  page with `fs.read` before reporting that nothing exists.
* **Facts are ranked by how rare the matching word is.** Scoring by raw overlap
  gave a word appearing in thirty facts the same weight as one appearing twice,
  so a question about a specific company was buried under generic ones. Each hit
  is now weighted by how uncommon its word is across the store, and a correction
  leads outright - the superseded fact must not outrank it by sharing more words.
* **Two settings that were dead are live.** `agency.json` has said 9000 memory
  chars and 12 context facts since the file was written; the code hardcoded 6000
  and 10, so the world brief was silently truncated mid-sentence for every agent
  and tuning the file changed nothing. Both are read now.
* **The critic sees the whole deliverable.** `review()` handed it the first 6000
  characters only, so on any longer memo it reported "truncated mid-sentence" - a
  defect in the review, not the memo. It now gets the whole thing, gets one retry
  if its reply does not parse (a single malformed reply used to mark a whole run
  unreviewed and score 0), and keeps the raw reply when it still cannot.
* **A company knowledge pack.** Three sourced vault pages - a deck transcribed page by
  page, the public record including the unflattering items a partner will find anyway, and
  a technical diligence read of the live build - plus 39 sourced facts. A summary question
  now answers from the material instead of reporting an empty file.

* **Every tool takes a key.** Settings used to list the fifty-four services with a blurb
  and a link to each vendor's site. It gives each of the fifty-four a key box instead,
  because the point of the screen is to hand over a credential, not to read a brochure.
  A key is written to `.env` next to `megha.py`, never to the repository, and it is read
  back masked only - the value never returns to the page. Type `-` to clear one.
* **The writable set is closed.** The variable a key lives in is derived from the tool,
  so a key box can only ever write that tool's own name - `PATH`, `LD_PRELOAD` and
  everything else are refused in the config layer, not merely left off the screen.
* **Pages take the screen.** The page you opened sat in a letterbox you scrolled inside.
  The list and the editor now fill the viewport, and the editor lifts out of the layout
  entirely - full screen, Escape to come back - when a long page needs all of it.
* **The schedule moved to Command.** A standing job is set up where you already decide
  what to run, not two screens away in Settings.
* **The reference leads with the technology.** It covers the mechanism, the reason it can
  reach users, and the network effect that compounds it, rather than figures nobody has
  built yet.

## 1.3.0 - you can touch it now

* **Pages.** Every markdown page in the workplace - vault, docs, notes, outbox - is
  listed, searchable, and clickable. Opening one gives you an editor. Saving keeps
  the previous version in `archive/edits/` first, always, because nothing here is
  overwritten in place, let alone deleted.
* **Settings says what it connects to.** A catalogue of the tools a partner already
  lives in - Calendly, Notion, Slack, Linear, Google Workspace, Stripe and 48 more
  across 13 categories - each with what it is for and the file-based way to feed it in.
* **Your schedule.** Standing jobs, created from the dashboard: a name, the goal in
  plain English, how often. Run one now to see it work before you trust it to a timer.
* **Deliverables are readable.** A finished run rendered as preformatted text and
  read as a wall. It is set as prose now - headings, lists, pull-quotes, links.
* **Two tests stopped assuming your machine.** The credential tripwire caught its own
  test fixture once that fixture became a tracked file, so the fixture builds its key
  at runtime instead of holding one; and "no key means offline" now runs against a
  scratch root rather than assuming the developer has no `.env`.

## 1.2.0 - the vault, a briefing, and two lies removed

* **The vault: a self-maintaining knowledge base.** `vault/` holds plain markdown
  pages joined by double-bracket links, with five agents looking after it. The
  split is the point: the agents that *analyse* it cannot write to it. Only the
  ingestor (new pages) and the linker (links) may change anything, and the curator
  may only *propose* removals - because nothing here is ever deleted.
  `python3 megha.py vault` prints the health report. The number worth watching is
  the **orphan rate**: the share of pages nothing links to.
* **A dashboard that says what needs you.** Command now opens with a briefing
  measured from this machine - approvals waiting, runs recorded and how many came
  back clean, who is on staff, and the vault's health. A new **Vault** page shows
  the same data in full: pages, links, orphan rate, stubs, broken links.
* **Light theme only.** The palette was contrast-checked against a white ground
  and the dark variants never were, so there is now one theme. The control reads
  `Light` and is disabled, rather than quietly doing something else.
* **Two false successes removed.** A run in which every agent failed was being
  filed as `ok`; it is now `failed`. And when the critic could not run - or
  answered in a shape we could not parse - the review reported `pass` with a score
  of 0. It now reports `unreviewed`. A green light from nobody is worse than an
  honest blank.
* **Abandoned renders no longer throw.** Leaving a page while its fetch was still
  in flight produced unhandled promise rejections across the dashboard. Every
  async renderer now checks its target still exists before painting.
* **Contrast and layout fixes**, found by looking at the rendered page rather than
  reading the source: the header's small-caps labels sat below AA on the
  houndstooth; an empty count pill made an idle sidebar item look selected; the
  Help button floated over a Bench tag (it is a circle now, and expands on hover).
* **369 tests pass**, `doctor` 16/16.

## 1.1.1 - renamed to MegHA OS, and her keys only

* **The product is MegHA OS.** `megha.py` is the launcher; `agency.py` stays as a
  working alias so nothing anyone scripted against breaks.
* **Nothing of ours ships with it.** The key value was stripped out of the local
  `.env` (the file and its variable names remain), `.env` is ignored and not
  tracked, and `tests/test_keys.py` fails the build if a credential ever appears
  in a tracked file or if `.env.example` gains a value.
* **`lanes()` no longer hands out secrets.** It returns a masked key plus
  `key_source`; the real value is resolved per call by `Config.lane_secret()`. A
  JSON dump of a lane can no longer leak a key.
* **`providers` now says whose key is paying**: `from .env`, `from environment`,
  `from agency.json`. On this machine it correctly reports `environment`.
* **Desktop launchers**: `Start MegHA OS.bat` (Windows) and `start-megha.command`
  (macOS) - check Python, run `doctor`, open the dashboard. A README section
  covers the three steps.
* Playbooks that had been imported as staff were re-filed under `skills/`; a
  playbook word now beats an `agent` word when the importer classifies a file.
* **304 tests pass** (up from 297).

## 1.1.0 - verified

* **297 tests pass** (`AGENCY_OFFLINE=1 python -m unittest discover -s tests -t .`).
* Parallel execution, proven by measurement: a live DeepSeek run reports
  `max_concurrent: 3` with four agents on one brief (84,976 tokens, review pass).
* The outbound gate: sends need a single-use ticket bound to the payload digest.
* Telegram adapter, provider failover, the tick, the importer, read-only mail and
  calendar connectors.
* Fixed: a bare environment (Task Scheduler, a pipe) gave Windows a cp1252
  console, and one emoji in the output killed the whole command. Streams are now
  pinned to UTF-8 with `errors="replace"`.
* Fixed: the roster-count assertions were frozen at the founding 29 and broke as
  soon as staff were imported. They are now derived from what is on disk.

## 1.0.0 — first release

- Zero-dependency kernel: markdown-frontmatter parser, agent loader, router,
  orchestrator (plan → delegate → review → synthesize), memory, sandboxed tools,
  journal, skills, queue, scheduler, local dashboard.
- 29 agents across five sectors, preloaded for a venture partner whose fund is
  built on cultural leaders.
- 12 playbooks matched by trigger, including the approval gate and crisis
  response.
- Profile system: self, world, voice, goals, network, rules, corrections, facts.
- Offline demo mode: the entire machine runs with no API key and no network.
- 14 providers auto-detected, including local Ollama.
- Test suite covering the parser, roster, router, memory, sandbox escapes, API
  response shapes, the orchestrator, CLI, dashboard routes and profile honesty.
  **223 tests, all green offline** (`python3 agency.py test`), plus a node
  harness that runs the dashboard's own shipped JS.

### Verified on a real model (DeepSeek, 2026-10-13)
- Team run end to end: plan → three agents → synthesis → critic review →
  revision pass → deliverable, 46,308 tokens, honest `UNVERIFIED` markers.
- Single run that wrote an artifact and refused to invent an LP name, asking for
  the two facts it actually needed.
- Dashboard driven in a browser: a job submitted from the composer came back
  `done` with the review score rendered.

### Found by testing, then fixed
- Agents called `fs.list` with a `glob` argument. Tools now accept common
  argument aliases and name their expected inputs in the error.
- The dashboard's Run button failed silently when the mode pill had no `on`
  class. Errors are now surfaced on screen, and the mode read is defensive.
- `@agent` typed into the composer was ignored in favour of the dropdown, while
  the placeholder promised the opposite.
- `meta.json` carried no review verdict, so the dashboard could not show a
  score. Every run and ask now records one.
- `ask` was invisible to the journal. It is now auditable like any other run.
- Onboarding wrote one file (`self.md`) while the docs claimed goals, voice and
  rules. It now writes one document per answer.
- `doctor` wrote its sandbox probe into the audit trail it is supposed to
  protect. It now probes `outbox/` and separately asserts that `journal/` writes
  are blocked.

## 1.1.0 - the platform release

Everything 1.0.0 claimed was true, and everything it admitted was missing.

* **Parallel execution.** A team run now dispatches its agents on a thread pool
  (`max_parallel`, default 3) and merges in plan order. Measured, not asserted:
  tests watch two agents in the model at the same moment, prove the merge is in
  plan order even when completion order differs, and prove one failing agent
  does not take the run down. Observed concurrency rides along in
  `stats["max_concurrent"]`.
* **The approval gate is code, not a prompt.** `mail.send`, `slack.post`,
  `telegram.send` and `http.post` cannot leave the machine without an approved
  ticket. The exact payload is staged to `outbox/pending/<id>.json`, tickets are
  single use, and they are bound to a digest of the payload, so approving one
  send cannot be replayed as another. 17 tests hold that line.
* **Telegram.** A real long-polling adapter: allowlisted chat ids only, no open
  port, `/ask`, `/team`, `/agents`, `/status`, `/approvals`, `/approve`,
  `/deny`. Every message becomes a journalled run; a failed run is reported as
  failed.
* **Provider failover.** Every lane with a key is tried in order, each lane
  keeps its own model name, and failures are recorded rather than hidden in
  `stats["lane_failures"]`. `agency.py providers --probe` answers "which of my
  keys are alive" in one command.
* **The tick.** `agency.py schedule describe|install|show|remove` wires the
  idempotent `jobs due` command to Task Scheduler or cron. Nothing schedules
  itself, and `remove` undoes it.
* **The importer.** 63 new members of staff came from the agent libraries in
  Documents, add-only and idempotent, with provenance recorded per member.
