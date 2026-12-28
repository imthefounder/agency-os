"""MegHA OS command line. Everything is one command away."""
from __future__ import annotations

import argparse
import getpass
import json
import time
import pathlib
import sys

from . import ui
from .config import Config
from .inbox import Inbox
from .approvals import Approvals
from .journal import Journal
from .jobs import Jobs
from .memory import Memory
from .orchestrator import Agency
from .agents import Roster, hire as hire_agent
from .skills import SkillLibrary
from .tools import ToolBox

from . import __version__ as VERSION   # single source of truth: kernel/__init__.py


def root_of(args):
    return pathlib.Path(getattr(args, "root", None) or pathlib.Path.cwd()).resolve()


def _print_json(payload):
    print(json.dumps(payload, indent=2, default=str, ensure_ascii=False))


# ----------------------------------------------------------------- commands
def _ask(prompt, default=""):
    """Read one line; Ctrl-D or Ctrl-C leaves her value alone instead of dying."""
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        return default


def _keys_wizard(config):
    """Her keys, pasted once. They land in this folder's .env and nowhere else.

    Printed back to her, always masked: a key she has already saved never
    reappears on screen, and this file is never committed.
    """
    from .config import PROVIDER_PRESETS
    snapshot = {row["name"]: row for row in config.settings_snapshot()["settings"]}
    ui.head("Your keys (BYOK)")
    ui.bullet("Nothing here is shared with us. Each key is written to .env in this folder,")
    ui.bullet("which is gitignored. Press Enter to skip or keep a value as it is.")
    order = ["deepseek", "openai", "anthropic", "gemini", "groq", "cerebras",
             "openrouter", "mistral", "nvidia", "moonshot"]
    updates = {}
    for name in order:
        if name not in PROVIDER_PRESETS:
            continue
        _base, env_name, _style = PROVIDER_PRESETS[name]
        row = snapshot.get(env_name) or {}
        shown = row.get("masked") or "not set"
        if row.get("set"):
            shown = "%s (%s)" % (shown, row.get("source") or "set")
        try:
            value = getpass.getpass("  %-11s %-34s > " % (name, shown))
        except (EOFError, KeyboardInterrupt):
            print()
            break
        except Exception:                                    # noqa: BLE001
            value = input("  %-11s %-34s > " % (name, shown))
        if value.strip():
            updates[env_name] = value.strip()
    extra = _ask("\n  Set up Telegram, email or Slack now? [y/N] ").strip().lower()
    if extra.startswith("y"):
        for label, env_name in (("Telegram bot token", "TELEGRAM_BOT_TOKEN"),
                                ("Telegram chat id", "TELEGRAM_CHAT_ID"),
                                ("Mail host (IMAP)", "IMAP_HOST"),
                                ("Mail user (IMAP)", "IMAP_USER"),
                                ("Mail password (IMAP)", "IMAP_PASS"),
                                ("Mail host (SMTP)", "SMTP_HOST"),
                                ("Mail user (SMTP)", "SMTP_USER"),
                                ("Mail password (SMTP)", "SMTP_PASS"),
                                ("Slack webhook url", "SLACK_WEBHOOK_URL")):
            value = _ask("  %-20s > " % label)
            if value == "":
                continue
            if value.strip():
                updates[env_name] = value.strip()
    if not updates:
        ui.bullet("nothing changed; add keys any time with: megha.py keys")
        return 0
    report = config.write_env(updates)
    ui.ok("saved %d setting(s) to %s" % (len(report.get("written", [])), config.env_path()))
    for name in report.get("written", []):
        ui.bullet("%s: set" % name)
    for name in report.get("refused", []):
        ui.warn("%s: refused (not a writable name)" % name)
    ui.bullet("check them with: megha.py providers --probe")
    return 0


def cmd_keys(args):
    """Her keys, in the terminal or read-only as JSON."""
    config = Config(root_of(args))
    if getattr(args, "json", False):
        snap = config.settings_snapshot()
        _print_json({"env_path": str(config.env_path()),
                     "settings": snap.get("settings", snap)})
        return 0
    if not sys.stdin.isatty():
        ui.warn("no terminal to ask in; paste keys in the dashboard Settings page, "
                "or edit .env by hand. Nothing was changed.")
        return 0
    _keys_wizard(config)
    return 0


def cmd_init(args):
    from .onboarding import needs_claim, run_init
    root = root_of(args)
    fresh = bool(getattr(args, "fresh", False))
    if getattr(args, "if_needed", False):
        # The launchers run this on every start: do nothing at all unless the
        # shipped sample profile is still unclaimed.
        fresh = True
        if not needs_claim(root):
            return 0
    answers = None
    if args.answers:
        answers = json.loads(pathlib.Path(args.answers).read_text(encoding="utf-8"))
    if fresh:
        print()
        print("  Make it yours: eight questions replace the sample profile that")
        print("  came in the folder. Your answers are written to profile/*.md; the")
        print("  sample is moved to archive/, never deleted.")
        print()
    result = run_init(root, interactive=not args.yes, answers=answers,
                      force=args.force, fresh=fresh)
    if result.get("skipped_all"):
        ui.warn("no answers given - the sample profile was left in place. "
                "Run `megha.py init --fresh` again when you are ready.")
        return 0
    ui.ok("onboarding complete: %s profile file(s), %s fact(s) recorded"
          % (len(result["profile_files"]), result["facts_added"]))
    if result.get("archived"):
        ui.bullet("sample profile moved to %s (nothing deleted)" % result["archived"])
    for path in result["profile_files"]:
        ui.bullet(path)
    config = Config(root_of(args))
    if args.yes or not sys.stdin.isatty():
        if config.describe()["offline"]:
            ui.bullet("no model key yet: run `megha.py keys`, or edit .env, or use the "
                    "dashboard Settings page. Until then I answer in demo mode.")
        return 0
    if _ask("\n  Add your model keys now? [Y/n] ").strip().lower() in ("", "y", "yes"):
        _keys_wizard(config)
    return 0


def cmd_doctor(args):
    root = root_of(args)
    config = Config(root)
    checks = []

    def add(name, ok, detail=""):
        # ok may be True, False, or None. None means "worth knowing, not a
        # defect" (no key in .env yet), so it must survive the coercion.
        checks.append({"check": name, "ok": None if ok is None else bool(ok),
                       "detail": detail})

    add("python >= 3.8", sys.version_info >= (3, 8), sys.version.split()[0])
    for rel in ("agents", "profile", "kernel", "skills", "web/index.html"):
        add("layout: %s" % rel, (root / rel).exists())
    roster = Roster(config.agents_dir)
    add("roster loads", not roster.errors,
        "%d agents%s" % (len(roster.agents),
                         "" if not roster.errors else " | " + "; ".join(roster.errors[:3])))
    library = SkillLibrary(config.skills_dir)
    add("skills load", len(library.skills) > 0, "%d skills" % len(library.skills))
    memory = Memory(root)
    stats = memory.stats()
    add("memory wired", True, "%d facts, %d profile docs" % (stats["facts"],
                                                             stats["profile_files"]))
    desc = config.describe()
    add("model provider", None if desc["offline"] else True,
        "%s / %s%s" % (desc["provider"], desc["model"],
                       "" if not desc["offline"] else " (offline demo mode — add a key to .env)"))
    box = ToolBox(config, memory=memory)
    try:
        box.fs_write("outbox/.doctor", "ok")
        read = box.fs_read("outbox/.doctor")
        add("tool sandbox write/read", read.strip() == "ok")
    except Exception as exc:  # noqa: BLE001
        add("tool sandbox write/read", False, str(exc))
    try:
        box.fs_read("../../etc/passwd")
        add("tool sandbox blocks escapes", False, "escape was allowed!")
    except Exception:
        add("tool sandbox blocks escapes", True)
    try:
        box.fs_write("journal/.doctor-probe", "should not land")
        add("audit trail protected", False, "agents can write the journal!")
    except Exception:
        add("audit trail protected", True, "write_scope=%s" % box.write_scope)
    journal = Journal(root)
    add("journal writable", journal.runs_dir is not None)
    add("tests present", (root / "tests").exists(),
        "%d test files" % len(list((root / "tests").glob("test_*.py")))
        if (root / "tests").exists() else "0")
    add("README present", (root / "README.md").exists())

    if args.json:
        _print_json({"root": str(root), "version": VERSION, "checks": checks,
                     "status": config.describe()})
        return 0 if all(c["ok"] for c in checks) else 1
    ui.header("MegHA OS doctor", "root: %s" % root)
    for row in checks:
        line = "%-34s %s" % (row["check"], row["detail"])
        if row["ok"] is None:
            ui.warn(line)
        elif row["ok"]:
            ui.ok(line)
        else:
            ui.fail(line)
    failed = [c for c in checks if c["ok"] is False]
    notes = [c for c in checks if c["ok"] is None]
    print()
    if failed:
        ui.warn("%d check(s) need attention" % len(failed))
        return 1
    # A note is not a defect: a fresh install with no key yet is healthy, and
    # the launcher treats a non-zero doctor as "do not open the dashboard".
    if notes:
        ui.ok("all %d checks passed" % (len(checks) - len(notes)))
        for n in notes:
            ui.warn("%s: %s" % (n["check"], n["detail"]))
        return 0
    ui.ok("all %d checks passed" % len(checks))
    return 0


def cmd_agents(args):
    roster = Roster(Config(root_of(args)).agents_dir)
    if args.json:
        _print_json(roster.summary())
        return 0
    ui.header("The team", "%d agents on the roster" % len(roster.agents))
    by_sector = roster.sectors()
    for sector in sorted(by_sector):
        print()
        print(ui.bold(sector.upper()))
        for agent in roster.agents:
            if agent.sector == sector:
                topics = ", ".join(agent.topics[:5])
                print("   %-2s %-22s %s" % (agent.emoji, agent.name,
                                            ui.dim(agent.role)))
                print("      %s" % ui.dim(topics))
    if roster.errors:
        print()
        for err in roster.errors:
            ui.warn(err)
    return 0


def cmd_hire(args):
    root = root_of(args)
    path = hire_agent(root / "agents", args.name, role=args.role,
                      sector=args.sector, tier=args.tier, emoji=args.emoji,
                      topics=[t.strip() for t in (args.topics or "").split(",") if t.strip()],
                      kpis=[k.strip() for k in (args.kpis or "").split(",") if k.strip()],
                      body=(pathlib.Path(args.body_file).read_text(encoding="utf-8")
                            if args.body_file else ""),
                      overwrite=args.force)
    ui.ok("hired: %s" % path.relative_to(root))
    ui.bullet("edit that file to change what they do — no code involved")
    return 0


def cmd_ask(args):
    agency = Agency(Config(root_of(args)), verbose=not args.quiet)
    result = agency.ask(args.task, agent_name=args.agent)
    if args.json:
        _print_json(result)
        return 0
    print()
    ui.header("%s -> %s" % (args.task[:60], result["agent"]))
    print(result["text"])
    return 0


def cmd_run(args):
    agency = Agency(Config(root_of(args)), verbose=not args.quiet)
    out = agency.run(args.goal, mode=args.mode, team_size=args.team,
                     max_revisions=args.revisions, write=args.write)
    if args.json:
        _print_json(out)
        return 0 if out["status"] == "ok" else 1
    print()
    ui.header("Deliverable", "run %s | %s | %s" % (
        out["run_id"], out["status"],
        "offline demo model" if agency.llm.offline else agency.llm.model))
    print(out["deliverable"])
    print()
    ui.bullet("transcript: %s" % out["transcript"])
    ui.bullet("artifacts:  %s" % (pathlib.Path(out["folder"]) / "artifacts"))
    stats = out["meta"].get("stats") or {}
    ui.bullet("tokens: %s | duration: %ss | agents: %s"
              % (stats.get("total_tokens", 0), stats.get("duration_s"),
                 ", ".join(stats.get("agents_used") or [])))
    return 0 if out["status"] == "ok" else 1


def cmd_skills(args):
    library = SkillLibrary(Config(root_of(args)).skills_dir)
    if args.json:
        _print_json(library.summary())
        return 0
    ui.header("Playbooks", "%d skill(s)" % len(library.skills))
    for skill in library.skills:
        print("\n  %s" % ui.bold(skill.name))
        print("    %s" % ui.dim(skill.description))
        print("    %s" % ui.dim("triggers: " + ", ".join(skill.triggers)))
    return 0


def cmd_memory(args):
    memory = Memory(root_of(args))
    if args.action == "show":
        for name, text in memory.profile_docs():
            print(ui.bold("== profile/%s ==" % name))
            print(text.strip()[:2000] + "\n")
        return 0
    if args.action == "search":
        rows = memory.search(args.query or "", limit=args.limit)
        for row in rows:
            print("- %s  %s" % (row.get("fact"), ui.dim("(%s)" % row.get("source"))))
        if not rows:
            ui.warn("nothing matched")
        return 0
    if args.action == "remember":
        row = memory.remember(args.query, source=args.source or "cli")
        ui.ok("remembered: %s" % row.get("fact")[:100])
        return 0
    if args.action == "correct":
        memory.correct(args.query, about=args.about or "", source=args.source or "she")
        ui.ok("correction recorded — it now outranks older facts")
        return 0
    if args.action == "note":
        memory.note(args.agent or "chief-of-staff", args.query)
        ui.ok("note added")
        return 0
    _print_json(memory.stats())
    return 0


def cmd_facts(args):
    memory = Memory(root_of(args))
    rows = memory.facts()
    if args.json:
        _print_json(rows)
        return 0
    ui.header("Facts", "%d recorded" % len(rows))
    for row in rows[-args.limit:]:
        print("- %s  %s" % (row.get("fact"), ui.dim("(%s)" % row.get("source"))))
    return 0


def cmd_task(args):
    inbox = Inbox(Config(root_of(args)).inbox_file)
    if args.action == "add":
        row = inbox.add(args.text, agent=args.agent, mode=args.mode,
                        priority=args.priority)
        ui.ok("queued %s: %s" % (row["id"], row["task"][:70]))
        return 0
    if args.action == "done":
        row = inbox.complete(args.text)
        (ui.ok if row else ui.fail)("task %s %s" % (args.text,
                                                    "done" if row else "not found"))
        return 0 if row else 1
    rows = inbox.all()
    if args.json:
        _print_json(rows)
        return 0
    ui.header("Inbox", "%s" % inbox.stats())
    for row in rows:
        mark = "x" if row.get("status") == "done" else " "
        print("[%s] %-5s p%s %s" % (mark, row.get("id"), row.get("priority"),
                                    row.get("task")[:80]))
    return 0


def cmd_jobs(args):
    root = root_of(args)
    jobs = Jobs(root)
    if args.action == "add":
        job = jobs.add(args.name, args.goal, agent=args.agent, mode=args.mode,
                       every_hours=args.every, template=args.template)
        ui.ok("job added: %s" % job.get("name"))
        return 0
    if args.action == "remove":
        ui.ok("removed %d job(s)" % jobs.remove(args.name))
        return 0
    if args.action in ("run", "due"):
        todo = jobs.due() if args.action == "due" else [
            j for j in jobs.all() if not args.name or j.get("name") == args.name]
        if not todo:
            ui.warn("nothing due")
            return 0
        agency = Agency(Config(root), verbose=not args.quiet)
        for job in todo:
            ui.step("job: %s" % job.get("name"))
            out = agency.run(job.get("goal"), mode=job.get("mode") or "single")
            jobs.mark_run(job.get("name"), run_id=out.get("run_id"))
            ui.ok("%s -> %s" % (job.get("name"), out.get("run_id")))
        return 0
    rows = jobs.all()
    due = {j.get("name") for j in jobs.due()}
    if args.json:
        _print_json(rows)
        return 0
    ui.header("Recurring work", "%d job(s)" % len(rows))
    for job in rows:
        flag = "DUE" if job.get("name") in due else "   "
        print("[%s] %-18s every %sh  last: %s" % (flag, job.get("name"),
                                                  job.get("every_hours"),
                                                  job.get("last_run") or "never"))
    return 0


def cmd_runs(args):
    journal = Journal(root_of(args))
    if args.show:
        data = journal.load(args.show)
        if not data["meta"]:
            ui.fail("no run matching %s" % args.show)
            return 1
        ui.header("Run %s" % data["meta"].get("id"),
                  "%s | %s" % (data["meta"].get("status"),
                               data["meta"].get("started")))
        print(ui.bold("goal: ") + str(data["meta"].get("goal")))
        print(ui.bold("agents: ") + ", ".join(data["meta"].get("agents_used") or []))
        print()
        for event in data["transcript"]:
            print("  %-8s %-14s %s" % (event.get("ts"), event.get("kind"),
                                       str(event.get("agent") or event.get("name") or "")[:60]))
        print()
        print(data["deliverable"][:3000])
        return 0
    rows = journal.list_runs(limit=args.limit)
    if args.json:
        _print_json(rows)
        return 0
    ui.header("Runs", "%s" % journal.stats())
    for row in rows:
        print("%-34s %-6s %-12s %s" % (row.get("id"), row.get("status"),
                                       row.get("started", "")[-8:],
                                       str(row.get("goal"))[:48]))
    return 0


def cmd_serve(args):
    """Serve the dashboard. Supervised by default: it does not exit on its own."""
    root = root_of(args)
    if getattr(args, "no_supervise", False):
        from .server import serve
        serve(root, port=args.port, host=args.host, open_browser=args.open)
        return 0
    from .supervisor import ServeSupervisor
    sup = ServeSupervisor(root, port=args.port, host=args.host,
                          open_browser=args.open).start()
    print("  leave this window open - close it (or ctrl-c) to stop MegHA OS")
    sup.wait(timeout=getattr(args, "timeout", None))
    return 0


def cmd_retention(args):
    """Show or apply the retention policy. Archiving moves data; it never deletes."""
    config = Config(root_of(args))
    from .retention import survey, apply as retention_apply
    if args.apply:
        report = retention_apply(config, dry_run=False)
        print(ui.bold("retention applied"))
        print("  runs archived:      %d" % len(report.get("moved") or []))
        print("  approvals archived: %d" % int(report.get("pending_archived") or 0))
        print("  sent archived:      %d" % int(report.get("sent_archived") or 0))
        print("  moved:              %.1f MB (still on disk, compressed)"
              % (report.get("freed_bytes", 0) / 1048576.0))
        print("  archive:            %s" % report.get("archive"))
        return 0
    row = survey(config)
    if getattr(args, "json", False):
        print(json.dumps(row, indent=2, default=str))
        return 0
    settings = row.get("settings") or {}
    ui.header("retention", "what the journal is allowed to grow into")
    print("  policy:      keep %s runs / %s days (compress over %s KB)"
          % (settings.get("keep_runs"), settings.get("keep_days"),
             settings.get("compress_over_kb")))
    print("  runs live:   %d (%.1f MB)"
          % (row.get("runs_total", 0), row.get("runs_live_bytes", 0) / 1048576.0))
    print("  to archive:  %d run(s), %.1f MB"
          % (row.get("runs_to_archive", 0), row.get("runs_to_archive_bytes", 0) / 1048576.0))
    print("  approvals:   %d pending, %d to archive"
          % (row.get("pending", 0), row.get("pending_to_archive", 0)))
    print("  oldest run:  %s" % row.get("oldest"))
    print("  archive to:  %s" % settings.get("archive"))
    print(ui.dim("  nothing is ever deleted - cold runs are compressed and moved"))
    return 0


def cmd_demo(args):
    root = root_of(args)
    agency = Agency(Config(root), verbose=True)
    ui.header("MegHA OS demo",
              "provider: %s | roster: %d agents | skills: %d"
              % (agency.llm.provider, len(agency.roster.agents),
                 len(agency.skills.skills)))
    goal = ("Prepare Megan's Monday: the three things that need her this week, "
            "the portfolio companies that need a nudge, and a first draft of the "
            "LP update opening.")
    agent, score, reasons = agency.router.route(goal)
    ui.step("router picked %s (%s)" % (agent.name, ", ".join(reasons[:3]) or "default"))
    out = agency.run(goal, mode="team", team_size=3, write=True)
    for kind, line in getattr(agency, "out", []):
        pass
    plan_events = [e for e in _read_events(out["transcript"]) if e.get("kind") == "plan"]
    if plan_events:
        ui.step("plan executed")
        for row in plan_events[0].get("plan") or []:
            ui.bullet("%s <- %s" % (row.get("agent"), str(row.get("task"))[:66]))
    print()
    ui.header("Deliverable", out["run_id"])
    print(out["deliverable"][:1500])
    print()
    ui.ok("demo complete — transcript: %s" % out["transcript"])
    return 0


def _read_events(path):
    import json as _json
    rows = []
    try:
        for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
            try:
                rows.append(_json.loads(line))
            except ValueError:
                continue
    except OSError:
        pass
    return rows


def cmd_stats(args):
    """Where the tokens went, and what the team has actually done."""
    agency = Agency(Config(root_of(args)), verbose=False)
    runs = agency.journal.list_runs(limit=10000)
    stats = agency.journal.stats()
    per_agent = {}
    tokens = 0
    failures = 0
    for run in runs:
        # list_runs() hands back the meta documents themselves, already flat.
        st = (run or {}).get("stats", {}) or {}
        tokens += int(st.get("tokens_total", 0) or 0)
        if (run or {}).get("status") != "ok":
            failures += 1
        for name in st.get("agents_used", []) or []:
            per_agent[name] = per_agent.get(name, 0) + 1
    payload = {
        "runs": stats.get("runs", len(runs)),
        "failed_runs": failures,
        "tokens_total": tokens,
        "avg_tokens_per_run": int(tokens / len(runs)) if runs else 0,
        "busiest_agents": sorted(per_agent.items(), key=lambda kv: -kv[1])[:8],
        "memory": agency.memory.stats(),
        "roster": len(agency.roster.agents),
        "skills": len(agency.skills.skills),
        "provider": agency.llm.stats(),
    }
    if getattr(args, "json", False):
        _print_json(payload)
        return 0
    ui.header("usage")
    ui.kv("runs", payload["runs"])
    ui.kv("failed", payload["failed_runs"])
    ui.kv("tokens", payload["tokens_total"])
    ui.kv("avg/run", payload["avg_tokens_per_run"])
    ui.kv("provider", "%s%s" % (payload["provider"].get("model"),
                                " (offline)" if payload["provider"].get("offline") else ""))
    ui.kv("memory", "%s facts, %s corrections, %s profile docs"
          % (payload["memory"].get("facts"), payload["memory"].get("corrections"),
             payload["memory"].get("profile_files")))
    if payload["busiest_agents"]:
        ui.header("busiest agents")
        for name, count in payload["busiest_agents"]:
            ui.kv(name, "%d run(s)" % count)
    return 0


def cmd_access(args):
    """Which folders outside the workplace agents are allowed to reach.

    Nothing outside the root is reachable until a human says so here. An agent
    cannot grant itself access - that is the whole point of the command.
    """
    import pathlib as _p
    from .tools import ToolBox
    config = Config(root_of(args))
    grants = ToolBox.load_grants(config.get("granted_roots"))
    action = getattr(args, "access_action", None) or "list"

    if action == "list":
        if args.json:
            _print_json({"granted_roots": grants})
            return 0
        ui.header("Access beyond the workplace",
                  "%d folder%s granted" % (len(grants), "" if len(grants) == 1 else "s"))
        if not grants:
            print("  none. Agents can only see this folder.")
            print()
            print(ui.dim("  let them read somewhere else:"))
            print(ui.dim('    python megha.py access grant "C:\\Users\\you\\Documents"'))
            print(ui.dim("  add --write if they should be allowed to change files there"))
            return 0
        for base, mode in sorted(grants.items()):
            print("  %-6s %s" % (mode, base))
        print()
        print(ui.dim("  revoke: python megha.py access revoke \"<folder>\""))
        return 0

    target = _p.Path(str(getattr(args, "path", "") or "")).expanduser()
    if not str(target):
        print("  give a folder: python megha.py access %s \"<folder>\"" % action)
        return 2
    target = target.resolve()
    if action == "grant":
        if not target.exists():
            print("  no such folder: %s" % target)
            return 1
        if not target.is_dir():
            print("  that is a file, not a folder: %s" % target)
            return 1
        try:
            target.relative_to(config.root.resolve())
            print("  %s is already inside the workplace - every agent can read it." % target)
            return 0
        except ValueError:
            pass
        mode = "readwrite" if getattr(args, "write", False) else "read"
        grants[str(target)] = mode
        config.write_setting("granted_roots", grants)
        print("  granted %s: %s" % (mode, target))
        if mode == "read":
            print(ui.dim("  agents can read it. Add --write to let them change files."))
        return 0

    if action == "revoke":
        if str(target) not in grants:
            print("  not granted: %s" % target)
            return 1
        grants.pop(str(target), None)
        config.write_setting("granted_roots", grants)
        print("  revoked: %s" % target)
        return 0

    print("  unknown: %s (use list, grant or revoke)" % action)
    return 2


def cmd_web(args):
    """Search the web, or read one page the way a browser renders it.

    Two ways in, deliberately: a wired search key gives ranked results, and the
    machine's own browser gives a way to look things up with no key at all. The
    fallback is the point - "she can search" should not depend on a purchase.
    """
    from .config import Config as _Config
    from .memory import Memory as _Memory
    from .tools import ToolBox, ToolError

    base = root_of(args)
    action = getattr(args, "web_action", None) or "check"
    box = ToolBox(_Config(base), _Memory(base))
    internet = bool(box.allow_network)

    if action == "check":
        browser = box.browser_binary()
        provider, where = box.search_provider()
        if args.json:
            _print_json({"network": internet, "browser": browser,
                         "search_key": provider or None, "key_source": where,
                         "search_keys": list(box.SEARCH_KEYS)})
            return 0
        ui.header("Looking things up from here", "")
        print("  network        %s" % ("on" if internet else
                                       "off  - set \"allow_network\": true in agency.json"))
        print("  browser        %s" % (browser or
                                       "none found - install Chrome or Edge, or set MEGHA_BROWSER"))
        print("  search key     %s" % (provider or
                                       "none - DuckDuckGo and the browser carry search,\n"
                                       "                 best-effort: those endpoints rate-limit "
                                       "automated\n                 queries, so a key is the "
                                       "reliable path"))
        print()
        print(ui.dim("  python megha.py web search \"query\"     ranked results"))
        print(ui.dim("  python megha.py web browse https://...  the page, rendered"))
        return 0

    if not internet:
        print("network is off. Set \"allow_network\": true in agency.json and try again.")
        return 2

    try:
        if action == "browse":
            got = box.web_browse(args.query[0] if args.query else "",
                                 max_chars=int(getattr(args, "chars", 6000) or 6000))
            if args.json:
                _print_json(got)
                return 0
            ui.header(got.get("title") or got["url"], "%s - %d chars" %
                      (got["engine"], got["chars"]))
            print(got["text"])
            return 0
        got = box.web_search(" ".join(args.query), count=int(getattr(args, "count", 5) or 5))
    except ToolError as exc:
        print("no. %s" % exc)
        return 2

    if args.json:
        _print_json(got)
        return 0
    ui.header("Web: %s" % got["query"], "%s, %d result%s" %
              (got["provider"], got["count"], "" if got["count"] == 1 else "s"))
    for row in got["results"]:
        print("  %s" % row.get("title", ""))
        print(ui.dim("    %s" % row.get("url", "")))
        if row.get("snippet"):
            print("    %s" % row["snippet"][:200])
        print()
    if got.get("note"):
        print(ui.dim("  %s" % got["note"]))
    return 0


def cmd_brain(args):
    """Ask everything it knows at once: facts, the vault, playbooks, her profile.

    One query, ranked hits, each labelled with where it came from - so a claim
    she reads back can always be traced to the note, the fact or the playbook
    that produced it.
    """
    import re as _re

    from .memory import Memory as _Memory

    base = root_of(args)
    mem = _Memory(base)
    query = " ".join(getattr(args, "query", []) or []).strip()
    limit = max(1, int(getattr(args, "limit", 8) or 8))
    if not query:
        print("brain needs something to look for: python megha.py brain \"fund II\"")
        return 2
    terms = [t for t in _re.split(r"[^0-9a-z]+", query.lower()) if len(t) > 2] or [query.lower()]

    hits = []
    try:
        for fact in mem.search(query, limit=limit):
            hits.append({"source": "memory", "where": fact.get("source", "") or "recorded",
                         "score": float(fact.get("score", 0) or 0) * 1.2 + 0.5,
                         "text": str(fact.get("fact", ""))})
    except Exception:                        # noqa: BLE001 - a thin memory is not an error
        pass

    def scan(folder, kind, weight):
        if not folder.exists():
            return
        for path in sorted(folder.rglob("*.md")):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            low = text.lower()
            score = sum(low.count(term) for term in terms) * weight
            if not score:
                continue
            line = next((row.strip() for row in text.splitlines()
                         if any(term in row.lower() for term in terms)), "")
            line = _re.sub(r"^[#>\-\*\s]+", "", line)
            hits.append({"source": kind, "where": str(path.relative_to(base)),
                         "score": score, "text": line[:220] or path.stem})

    scan(base / "vault", "vault", 1.0)
    scan(base / "profile", "profile", 0.8)
    scan(base / "skills", "playbook", 0.6)
    scan(base / "agents", "roster", 0.4)

    hits.sort(key=lambda row: -row["score"])
    hits = hits[:limit]
    if args.json:
        _print_json({"query": query, "count": len(hits), "results": hits})
        return 0
    ui.header("Everything it knows about: %s" % query, "%d hit%s" %
              (len(hits), "" if len(hits) == 1 else "s"))
    if not hits:
        print("  nothing recorded yet. Teach it with: python megha.py memory --teach \"...\"")
        return 0
    for row in hits:
        print("  %-9s %s" % (row["source"], row["text"][:160]))
        print(ui.dim("            %s" % row["where"]))
    return 0


def cmd_config(args):
    config = Config(root_of(args))
    desc = config.describe()
    if args.json:
        _print_json(desc)
        return 0
    ui.header("Configuration", "root: %s" % config.root)
    for key, val in desc.items():
        print("  %-14s %s" % (key, val))
    print()
    print(ui.dim("  set keys in .env (OPENAI_API_KEY, ANTHROPIC_API_KEY, ...)"))
    print(ui.dim("  or switch provider in agency.json"))
    return 0


def cmd_test(args):
    import unittest
    root = root_of(args)
    sys.path.insert(0, str(root))
    suite = unittest.defaultTestLoader.discover(str(root / "tests"),
                                                pattern="test_*.py",
                                                top_level_dir=str(root))
    result = unittest.TextTestRunner(verbosity=2 if args.verbose else 1).run(suite)
    return 0 if result.wasSuccessful() else 1


def cmd_vault(args):
    """Measure the knowledge vault. Read-only unless --log is given."""
    from . import vault as vault_mod
    root = root_of(args)
    path = args.path or str(root / vault_mod.DEFAULT_REL)
    if not pathlib.Path(path).is_dir():
        print("  no vault at %s" % path)
        return 1
    if args.log:
        vault_mod.append_log(path, args.log)
    if args.json:
        _print_json(vault_mod.analyse(path))
        return 0
    ui.header("Vault", "the workplace's own knowledge base - read-only")
    print(vault_mod.report(path))
    return 0


# ----------------------------------------------------------------- parser
def cmd_import(args):
    """Turn an existing pile of agent markdown into staff."""
    from .importer import Importer
    config = Config(root_of(args))
    importer = Importer(config)
    stats = importer.import_path(args.path, kind=args.kind, limit=args.limit,
                                 dry_run=args.dry_run, refresh=args.refresh)
    if args.json:
        _print_json({"agents": [n for n, _ in stats["agents"]],
                     "skills": [n for n, _ in stats["skills"]],
                     "skipped": [[n, r] for n, r in stats["skipped"]],
                     "rejected": [[n, r] for n, r in stats["rejected"]],
                     "scanned": stats["scanned"]})
        return 0
    ui.header("Import", "%s%s" % (args.path, " (dry run)" if args.dry_run else ""))
    print("  scanned %d markdown file(s)" % stats["scanned"])
    if stats["agents"]:
        print("\n  agents imported (%d):" % len(stats["agents"]))
        for name, src in stats["agents"][:40]:
            print("    + %-34s <- %s" % (name, pathlib.Path(src).name))
    if stats["skills"]:
        print("\n  playbooks imported (%d):" % len(stats["skills"]))
        for name, src in stats["skills"][:40]:
            print("    + %-34s <- %s" % (name, pathlib.Path(src).name))
    if stats.get("refreshed"):
        print("\n  regenerated %d imported file(s) from source "
              "(your originals were not touched)" % len(stats["refreshed"]))
    if stats["skipped"]:
        print("\n  skipped %d (already on staff - nothing overwritten)" % len(stats["skipped"]))
    if stats["rejected"]:
        print("\n  not usable (%d):" % len(stats["rejected"]))
        for name, why in stats["rejected"][:12]:
            print("    - %-30s %s" % (name, why[:60]))
    total = len(stats["agents"]) + len(stats["skills"])
    ui.ok("%d new %s" % (total, "member" if total == 1 else "members")) if total else ui.warn("nothing new")
    return 0


def cmd_providers(args):
    """Which keys are alive, in the order the workforce would try them."""
    from .llm import LLM
    config = Config(root_of(args))
    lanes = config.lanes()
    offline = config.offline_requested()
    if args.probe and not offline:
        rows = LLM(config).probe()
    else:
        rows = [{"provider": lane["name"], "model": lane["model"],
                 "key_present": True,
                 "key_source": lane.get("key_source", "?")} for lane in lanes]
    if args.json:
        _print_json({"lanes": rows, "offline": offline,
                     "chain": [r["provider"] for r in rows]})
        return 0
    ui.header("Provider lanes", "%d with a key" % len(rows))
    if offline:
        print("  offline mode is on - probes skipped (unset AGENCY_OFFLINE to test)")
    if not rows:
        print("  no keys found. Yours go in .env - the names are spelled out in"
              " .env.example.")
        return 1
    for row in rows:
        if row.get("ok") is True:
            mark, tail = "ok", "%s ms | %s" % (row.get("ms"), row.get("reply"))
        elif row.get("ok") is False:
            mark, tail = "dead", str(row.get("error"))[:110]
        else:
            mark, tail = "key", "(not probed)"
        print("  %-12s %-22s %-5s %-12s %s" % (row["provider"], row["model"],
                                                  mark,
                                                  "from " + row.get("key_source", "?"),
                                                  tail))
    bad = [r["provider"] for r in rows if r.get("ok") is False]
    if bad:
        print("\n  %d lane(s) failing: %s" % (len(bad), ", ".join(bad)))
        print("  the workforce walks to the next live lane on its own.")
    return 0


def cmd_approvals(args):
    apr = Approvals(root_of(args))
    rows = apr.all() if args.all else apr.pending()
    if args.json:
        _print_json({"pending": apr.pending(), "stats": apr.stats()})
        return 0
    ui.header("Approvals", "%s" % apr.stats())
    if not rows:
        print("  nothing waiting on you" if not args.all else "  no history")
        return 0
    for row in rows:
        print("  %-18s %-9s %-12s %s" % (row["id"], row["status"], row["action"],
                                         str(row["agent"])[:16]))
        print("      %s" % json.dumps(row["payload"], ensure_ascii=False)[:150])
    if not args.all:
        print("\n  approve with: agency.py approve <%s>" % rows[0]["id"])
    return 0


def cmd_approve(args):
    try:
        row = Approvals(root_of(args)).approve(args.id, note=args.note)
    except (KeyError, ValueError) as exc:
        ui.fail(str(exc))
        return 1
    ui.ok("approved %s (%s)" % (row["id"], row["action"]))
    print("  payload staged at outbox/pending/%s.json" % row["id"])
    print("  an agent can now send it once by passing ticket=%s" % row["id"])
    return 0


def cmd_deny(args):
    try:
        row = Approvals(root_of(args)).deny(args.id, note=args.note)
    except (KeyError, ValueError) as exc:
        ui.fail(str(exc))
        return 1
    ui.ok("denied %s (%s)" % (row["id"], row["action"]))
    return 0


def cmd_telegram(args):
    from .telegram import TelegramBot, TelegramError
    from .runner import Runner
    config = Config(root_of(args))
    bot = TelegramBot(config)
    if args.whoami:
        print("token set:", bool(bot.token))
        print("allowed chats:", sorted(bot.allowed) or "none - bot answers nobody")
        return 0
    runner = Runner(config, keep=24)
    ui.header("MegHA OS on Telegram",
              "polling as a long-running client; Ctrl+C to stop")
    try:
        bot.run_forever(runner, once=args.once)
    except TelegramError as exc:
        ui.fail(str(exc))
        return 1
    if args.once:
        ui.ok("polled once, %d update(s) seen" % bot.seen)
    return 0


def cmd_schedule(args):
    from .schedule import install, remove, show, describe
    root = str(root_of(args).resolve())
    if args.action == "show":
        print(show(root))
        return 0
    if args.action == "describe":
        print(describe(root, args.every))
        return 0
    if args.action == "install":
        return install(root, args.every, verbose=True)
    if args.action == "remove":
        return remove(root, verbose=True)
    ui.fail("unknown action")
    return 1


def build_parser():
    parser = argparse.ArgumentParser(
        prog="agency.py",
        description="MegHA OS — a zero-dependency multi-agent workplace you own.")
    parser.add_argument("--root", help="agency folder (default: current directory)")
    parser.add_argument("--version", action="version", version="MegHA OS " + VERSION)
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("init", help="interview + write your profile")
    p.add_argument("--yes", action="store_true", help="accept every default")
    p.add_argument("--answers", help="JSON file of answers")
    p.add_argument("--force", action="store_true",
                   help="overwrite the files that are already there")
    p.add_argument("--fresh", action="store_true",
                   help="archive the shipped sample profile and build yours from your answers")
    p.add_argument("--if-needed", dest="if_needed", action="store_true",
                   help="only run while the sample profile is still unclaimed (launchers)")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("doctor", help="self-check the whole install")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("agents", help="list the roster")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_agents)

    p = sub.add_parser("hire", help="add a new agent (writes a markdown file)")
    p.add_argument("name")
    p.add_argument("--role", default="")
    p.add_argument("--sector", default="general")
    p.add_argument("--tier", default="tactical", choices=["strategic", "tactical"])
    p.add_argument("--emoji", default="*")
    p.add_argument("--topics", default="")
    p.add_argument("--kpis", default="")
    p.add_argument("--body-file")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_hire)

    p = sub.add_parser("ask", help="one agent answers one task")
    p.add_argument("task")
    p.add_argument("--agent")
    p.add_argument("--json", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser("run", help="route + plan + delegate + review")
    p.add_argument("goal")
    # The kernel has three shapes and the dashboard offers all three; the CLI
    # used to accept two, so `--mode swarm` - the flag the README, the
    # troubleshooting page and the dashboard all print - was rejected by
    # argparse. A documented flag that does not exist is a broken promise.
    p.add_argument("--mode", default="team", choices=["single", "team", "swarm"])
    # One seat count, two spellings: --team-size is what the docs say.
    p.add_argument("--team", "--team-size", dest="team", type=int, default=3)
    p.add_argument("--revisions", type=int, default=1)
    p.add_argument("--write", action="store_true", help="save deliverable to outbox/")
    p.add_argument("--json", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("team", help="alias for run --mode team")
    p.add_argument("goal")
    p.add_argument("--team", type=int, default=3)
    p.add_argument("--write", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.set_defaults(func=lambda a: cmd_run(argparse.Namespace(
        goal=a.goal, mode="team", team=a.team, revisions=1, write=a.write,
        json=a.json, quiet=a.quiet, root=a.root)))

    p = sub.add_parser("skills", help="list playbooks")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_skills)

    p = sub.add_parser("memory", help="inspect and teach the memory")
    p.add_argument("action", nargs="?", default="stats",
                   choices=["show", "search", "remember", "correct", "note", "stats"])
    p.add_argument("query", nargs="?", default="")
    p.add_argument("--source")
    p.add_argument("--about")
    p.add_argument("--agent")
    p.add_argument("--limit", type=int, default=10)
    p.set_defaults(func=cmd_memory)

    p = sub.add_parser("facts", help="list recorded facts")
    p.add_argument("--limit", type=int, default=25)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_facts)

    p = sub.add_parser("task", help="the inbox queue")
    p.add_argument("action", nargs="?", default="list", choices=["add", "list", "done"])
    p.add_argument("text", nargs="?", default="")
    p.add_argument("--agent")
    p.add_argument("--mode", default="single")
    p.add_argument("--priority", type=int, default=3)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_task)

    p = sub.add_parser("jobs", help="recurring work")
    p.add_argument("action", nargs="?", default="list",
                   choices=["list", "add", "due", "run", "remove"])
    p.add_argument("name", nargs="?", default="")
    p.add_argument("--goal", default="")
    p.add_argument("--agent")
    p.add_argument("--mode", default="single")
    p.add_argument("--every", type=float, default=24, help="hours between runs")
    p.add_argument("--template")
    p.add_argument("--json", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.set_defaults(func=cmd_jobs)

    p = sub.add_parser("runs", help="run history")
    p.add_argument("show", nargs="?", default="")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_runs)

    p = sub.add_parser("serve", help="local dashboard (supervised: stays up)")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--open", action="store_true")
    p.add_argument("--no-supervise", action="store_true",
                   help="plain serve_forever loop, no supervisor")
    p.add_argument("--timeout", type=float, default=None,
                   help="stop after N seconds (scripts/tests only)")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("demo", help="run the whole workplace, no keys needed")
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("stats", help="token spend and usage at a glance")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("import", help="bring existing agent markdown onto staff")
    p.add_argument("path")
    p.add_argument("--as", dest="kind", default="auto",
                   choices=["auto", "agent", "skill"])
    p.add_argument("--limit", type=int, default=200)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--refresh", action="store_true",
                   help="regenerate files this importer made (never your sources)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("web", help="look things up: search, or read a page rendered")
    p.add_argument("web_action", nargs="?", default="check",
                   choices=["check", "search", "browse"])
    p.add_argument("query", nargs="*", help="words to search, or the URL to read")
    p.add_argument("--count", type=int, default=5, help="results to ask for")
    p.add_argument("--chars", type=int, default=6000, help="how much of the page to print")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_web)

    p = sub.add_parser("brain", help="search everything it knows at once")
    p.add_argument("query", nargs="*", help="what to look for")
    p.add_argument("--limit", type=int, default=8, help="how many hits")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_brain)

    p = sub.add_parser("providers", help="which keys are alive")
    p.add_argument("--probe", action="store_true", help="make one tiny call per lane")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_providers)

    p = sub.add_parser("approvals", help="what is waiting for your yes")
    p.add_argument("--all", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_approvals)

    p = sub.add_parser("approve", help="release a staged outbound action")
    p.add_argument("id")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_approve)

    p = sub.add_parser("deny", help="kill a staged outbound action")
    p.add_argument("id")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_deny)

    p = sub.add_parser("telegram", help="answer her from Telegram")
    p.add_argument("--once", action="store_true", help="poll once and exit")
    p.add_argument("--whoami", action="store_true", help="show config, no network")
    p.set_defaults(func=cmd_telegram)

    p = sub.add_parser("schedule", help="let Windows Task Scheduler run the queue")
    p.add_argument("action", nargs="?", default="show",
                   choices=["show", "describe", "install", "remove"])
    p.add_argument("--every", type=int, default=15, help="minutes between ticks")
    p.set_defaults(func=cmd_schedule)

    p = sub.add_parser("config", help="show what provider/model is in use")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_config)

    p = sub.add_parser("retention",
                       help="show or apply the journal retention policy")
    p.add_argument("--apply", action="store_true",
                   help="archive the cold tail now (moves and compresses, never deletes)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_retention)

    p = sub.add_parser("access",
                       help="folders outside this one that agents may reach")
    p.add_argument("access_action", nargs="?", default="list",
                   choices=["list", "grant", "revoke"])
    p.add_argument("path", nargs="?", default="")
    p.add_argument("--write", action="store_true",
                   help="let agents change files there, not just read")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_access)

    p = sub.add_parser("test", help="run the test suite")
    p.add_argument("--verbose", action="store_true")
    p.set_defaults(func=cmd_test)

    p = sub.add_parser("vault", help="measure the knowledge vault (read-only)")
    p.add_argument("path", nargs="?", default=None,
                   help="vault folder (default: the repo's vault/)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--log", metavar="TEXT",
                   help="append a maintenance entry to the vault's log.md")
    p.set_defaults(func=cmd_vault)

    p = sub.add_parser("keys", help="paste your own provider keys (BYOK)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_keys)
    return parser


def make_streams_utf8():
    """Windows hands a bare environment (Task Scheduler, a service, a pipe) a
    cp1252 console, where printing an emoji raises UnicodeEncodeError and takes
    the whole command down. Pin the streams to UTF-8 and never die on output."""
    for stream in (sys.stdout, sys.stderr):
        if not hasattr(stream, "reconfigure"):
            continue        # already redirected to something plain (pytest, StringIO)
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:   # noqa: BLE001 - a stream we cannot retune is fine
            pass
    return True


def main(argv=None):
    make_streams_utf8()
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # argparse signals usage errors with SystemExit
        return exc.code if isinstance(exc.code, int) else 2
    if not getattr(args, "command", None):
        return cmd_welcome(args)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        ui.warn("interrupted")
        return 130
    except Exception as exc:  # noqa: BLE001
        ui.fail("%s: %s" % (type(exc).__name__, exc))
        return 1


def cmd_welcome(args):
    root = root_of(args)
    config = Config(root)
    roster = Roster(config.agents_dir)
    ui.header("MegHA OS " + VERSION,
              "a multi-agent workplace that runs on plain Python — no pip install")
    lanes = config.lanes()
    print(ui.dim("  root:      %s" % root))
    print(ui.dim("  agents:    %d" % len(roster.agents)))
    print(ui.dim("  skills:    %d" % len(SkillLibrary(config.skills_dir).skills)))
    print(ui.dim("  keys:      %s" % (", ".join(l["name"] for l in lanes) if lanes
                                      else "none yet — offline demo mode")))
    print()
    print(ui.bold("  Your keys, your machine:"))
    print("    Nothing is bundled with this copy. Every model call is billed to a")
    print("    key YOU put in .env, and nothing leaves this computer except that call.")
    print("      1.  copy .env.example  ->  .env")
    print("      2.  paste your key after the matching name (DEEPSEEK_API_KEY=...)")
    print("      3.  python3 megha.py providers      # which of your keys are live")
    print("    Without a key it still runs: offline demo mode, every answer labelled.")
    print()
    print(ui.bold("  Start here:"))
    print("    python3 megha.py demo             # watch the team run (no keys needed)")
    print("    python3 megha.py doctor           # is everything wired?")
    print("    python3 megha.py agents           # who works here")
    print('    python3 megha.py ask "draft a note to a founder"')
    print('    python3 megha.py run "prep Monday" --mode team --write')
    print("    python3 megha.py serve            # dashboard at 127.0.0.1:8765")
    print()
    print(ui.bold("  Make it yours:"))
    print("    python3 megha.py init             # 10 questions, then every agent knows you")
    print("    python3 megha.py hire newsletter-writer --role 'writes the weekly LP note'")
    print("    python3 megha.py telegram         # answer it from your phone instead")
    return 0


if __name__ == "__main__":
    sys.exit(main())
