"""Local dashboard: stdlib http.server. Binds to 127.0.0.1 only.

    python3 agency.py serve            # http://127.0.0.1:8765
    python3 agency.py serve --port 9000
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .config import Config
from .jobs import TEMPLATES as TEMPLATE_NAMES


from .orchestrator import Agency
from .runner import Runner

STATE = {"started": None, "port": None, "host": None, "restarts": 0,
         "last_restart": None, "stopped": False, "pid": None, "tick": None}


AT_AGENT = re.compile(r"^@([a-z0-9_\-]+)\s*", re.I)


def parse_at_agent(text, agent=None, roster=None):
    """`@chief-of-staff draft the memo` aims a job at one person, in the text.

    Typing the name is more deliberate than a dropdown left over from the last
    job, so the text wins. An @ that is not on the roster is left alone: it is
    probably part of the brief. Returns (agent_name_or_None, brief).
    """
    raw = str(text or "")
    match = AT_AGENT.match(raw.strip())
    if not match:
        return (agent or None), raw
    name = match.group(1).lower()
    if roster is not None and roster.get(name) is None:
        return (agent or None), raw
    brief = raw.strip()[match.end():].strip()
    return name, (brief or raw.strip())


def state_snapshot():
    import os
    snap = dict(STATE)
    snap["uptime_s"] = round(time.time() - snap["started"], 1) if snap.get("started") else 0
    snap["threads"] = threading.active_count()
    snap["pid"] = os.getpid()
    try:
        from .supervisor import process_usage
        snap.update(process_usage())
    except Exception:                                        # noqa: BLE001
        pass
    return snap


def _ceiling():
    """What this machine will actually carry in one run."""
    try:
        from .supervisor import host_ceiling
        return host_ceiling()
    except Exception:                                        # noqa: BLE001
        return 4


def _roster_size(config):
    """How many agents are on the bench at all."""
    try:
        from .agents import Roster
        return len(Roster(config.agents_dir).summary())
    except Exception:                                        # noqa: BLE001
        return 0


def insights(config, runner=None):
    """What the last N runs actually did. Numbers from the journal, not vibes."""
    from .journal import Journal
    runs = Journal(config.root).list_runs(limit=200)
    by_status = {}
    tokens = 0
    per_day = {}
    agents = {}
    durations = []
    for row in runs:
        status = str(row.get("status") or "unknown")
        by_status[status] = by_status.get(status, 0) + 1
        stats = row.get("stats") or {}
        tokens += int(stats.get("total_tokens") or 0)
        if stats.get("duration_s"):
            durations.append(float(stats["duration_s"]))
        for name in stats.get("agents_used") or []:
            agents[name] = agents.get(name, 0) + 1
        day = str(row.get("started") or "")[:10]
        if day:
            per_day[day] = per_day.get(day, 0) + 1
    concurrency = max([max(int((row.get("stats") or {}).get("max_concurrent") or 0),
                       int((row.get("stats") or {}).get("parallel_workers") or 0))
                   for row in runs] or [0])
    return {
        "runs": len(runs),
        "by_status": by_status,
        "tokens": tokens,
        "per_day": dict(sorted(per_day.items())[-14:]),
        "top_agents": sorted(agents.items(), key=lambda kv: -kv[1])[:12],
        "avg_duration_s": round(sum(durations) / len(durations), 2) if durations else 0,
        "peak_concurrency": concurrency,
        "max_parallel": config.get("max_parallel"),
        # max_parallel is the *setting* - the width a run starts at. ceiling is
        # what this machine will actually carry, and roster is how many agents
        # are on the bench. The dashboard needs all three: reading the setting
        # as if it were the machine's limit is how the tab came to say "your
        # machine allows up to 36" when the box next to it accepts 62.
        "ceiling": _ceiling(),
        "roster": _roster_size(config),
        "offline": not bool(config.lanes()),
        "lanes": [{"name": lane["name"], "model": lane["model"],
                   "key_source": lane.get("key_source")} for lane in config.lanes()],
    }


def make_handler(config, runner, web_dir):

    class Handler(BaseHTTPRequestHandler):
        server_version = "MegHAOS/1.0"
        protocol_version = "HTTP/1.1"      # keep-alive: a dashboard is many small reads
        timeout = 30                       # a stalled client cannot pin a thread forever

        def _roster(self):
            # imported here, not at module level: agents.py reaches back into
            # config, and a top-level import would close the loop.
            from .agents import Roster
            return Roster(config.agents_dir)

        def log_message(self, fmt, *args):
            if config.get("http_logs"):
                BaseHTTPRequestHandler.log_message(self, fmt, *args)

        # --- helpers ------------------------------------------------
        def _json(self, payload, code=200):
            body = json.dumps(payload, default=str).encode("utf-8")
            self.send_response(code)
            self.send_header("content-type", "application/json; charset=utf-8")
            self.send_header("content-length", str(len(body)))
            self.send_header("cache-control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _file(self, path, ctype):
            try:
                body = pathlib.Path(path).read_bytes()
            except OSError:
                return self._json({"error": "not found"}, 404)
            self.send_response(200)
            self.send_header("content-type", ctype)
            self.send_header("content-length", str(len(body)))
            # no-cache, not no-store: the browser revalidates every load, so an
            # edited dashboard shows up on refresh instead of a heuristically
            # cached copy. (Heuristic caching served a stale page during the
            # design pass and cost ten minutes of chasing a CSS rule.)
            self.send_header("cache-control", "no-cache")
            self.end_headers()
            self.wfile.write(body)

        def _body(self):
            length = int(self.headers.get("content-length") or 0)
            if not length:
                return {}
            raw = self.rfile.read(length).decode("utf-8", "replace")
            try:
                return json.loads(raw)
            except ValueError:
                return {k: v[0] for k, v in urllib.parse.parse_qs(raw).items()}

        # --- reading and editing the workplace's own writing -----------------
        # Most of the dashboard is read-only: you can see what the workplace
        # did, but not change it. Notes are the exception. These helpers let a
        # page be clicked and edited, with two hard limits that exist so nobody
        # can lose work - a path must resolve inside the workplace and inside
        # one of the writing folders, and every save archives the previous
        # version first. Nothing here is overwritten in place, let alone
        # deleted. (Same rule as the rest of the system: nothing is ever
        # deleted, so a save is really an append with a tidy name.)

        EDIT_ROOTS = ("vault", "notes", "docs", "outbox")

        def _edit_target(self, config, rel):
            """Resolve a client-supplied path, or return None if it escapes."""
            rel = str(rel or "").strip().replace("\\", "/").lstrip("/")
            if not rel or not rel.lower().endswith(".md"):
                return None
            root = pathlib.Path(config.root).resolve()
            target = (root / rel).resolve()
            if root not in target.parents:
                return None
            if target.relative_to(root).parts[0].lower() not in self.EDIT_ROOTS:
                return None
            return target

        def _files(self, config):
            """Every markdown page she is allowed to open, most recent first."""
            root = pathlib.Path(config.root)
            out = []
            for top in self.EDIT_ROOTS:
                base = root / top
                if not base.is_dir():
                    continue
                for path in sorted(base.rglob("*.md")):
                    if not path.is_file():
                        continue
                    try:
                        stat = path.stat()
                        text = path.read_text(encoding="utf-8", errors="replace")
                    except OSError:
                        continue
                    out.append({
                        "path": path.relative_to(root).as_posix(),
                        "name": path.name,
                        "folder": top,
                        "words": len(text.split()),
                        "bytes": stat.st_size,
                        "edited": stat.st_mtime,
                    })
            out.sort(key=lambda row: row["edited"], reverse=True)
            return {"files": out, "roots": list(self.EDIT_ROOTS)}

        def _file_read(self, config, rel):
            target = self._edit_target(config, rel)
            if target is None:
                return self._json({"error": "not an editable page"}, 400)
            if not target.exists():
                return self._json({"error": "no such page"}, 404)
            root = pathlib.Path(config.root)
            text = target.read_text(encoding="utf-8", errors="replace")
            stat = target.stat()
            return self._json({
                "path": target.relative_to(root).as_posix(),
                "text": text,
                "lines": text.count("\n") + 1,
                "edited": stat.st_mtime,
            })

        def _archive(self, config, body):
            """Move a page or a run out of the way, and keep it.

            Archiving is the strongest thing this workplace does to something
            it no longer wants in front of it: the item leaves the lists, and
            stops being part of the workspace that ships, but it still exists
            on disk and can still be opened. Nothing is deleted - not here, and
            not anywhere else in this system.
            """
            import shutil

            root = pathlib.Path(config.root).resolve()
            kind = str(body.get("kind") or "").strip().lower()

            if kind == "page":
                src = self._edit_target(config, body.get("path"))
                if src is None:
                    return self._json({"error": "not a page you can change"}, 400)
                dest_dir = root / "archive" / "pages"
                dest = dest_dir / src.name
            elif kind == "run":
                runs = (root / "journal" / "runs").resolve()
                run_id = str(body.get("id") or "").strip()
                src = (runs / run_id).resolve()
                # a run id is the name of a folder, never a path of its own
                if not run_id or src.parent != runs:
                    return self._json({"error": "not a run"}, 400)
                dest_dir = root / "archive" / "runs"
                dest = dest_dir / run_id
            else:
                return self._json({"error": "kind must be page or run"}, 400)

            if not src.exists():
                return self._json({"error": "not found"}, 404)
            dest_dir.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                # already something of that name; keep both rather than choose
                dest = dest_dir / ("%s.%s" % (dest.name, time.strftime("%Y%m%d-%H%M%S")))
            shutil.move(str(src), str(dest))
            moved = dest.relative_to(root).as_posix()
            return self._json({
                "ok": True, "kind": kind, "moved_to": moved,
                "note": "Nothing was deleted. It moved to %s and is still readable." % moved,
            })

        def _file_write(self, config, body):
            target = self._edit_target(config, body.get("path"))
            if target is None:
                return self._json({"error": "not an editable page"}, 400)
            text = body.get("text")
            if not isinstance(text, str):
                return self._json({"error": "text required"}, 400)
            if len(text) > 400000:
                return self._json({"error": "too large"}, 413)
            root = pathlib.Path(config.root)
            archived = None
            if target.exists():
                old = target.read_text(encoding="utf-8", errors="replace")
                if old == text:
                    return self._json({"path": target.relative_to(root).as_posix(),
                                       "saved": True, "unchanged": True})
                stamp = time.strftime("%Y%m%d-%H%M%S")
                keep = root / "archive" / "edits" / ("%s-%s" % (stamp, target.name))
                keep.parent.mkdir(parents=True, exist_ok=True)
                keep.write_text(old, encoding="utf-8")
                archived = keep.relative_to(root).as_posix()
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
            return self._json({"path": target.relative_to(root).as_posix(),
                               "saved": True, "archived": archived})

        def _events(self, config, runner):
            """One long-lived connection, pushed from here. No polling storm."""
            self.send_response(200)
            self.send_header("content-type", "text/event-stream; charset=utf-8")
            self.send_header("cache-control", "no-store")
            self.send_header("connection", "keep-alive")
            self.end_headers()
            tick = 0
            try:
                while True:
                    payload = {"ts": time.time(), "supervisor": state_snapshot()}
                    try:
                        payload["jobs"] = runner.recent(limit=8)
                    except Exception:                        # noqa: BLE001
                        payload["jobs"] = []
                    if tick % 4 == 0:                            # slower-moving facts
                        try:
                            from .approvals import Approvals
                            payload["approvals"] = len(Approvals(config.root).pending())
                        except Exception:                        # noqa: BLE001
                            payload["approvals"] = None
                    self.wfile.write(("data: %s\n\n"
                                      % json.dumps(payload, default=str)).encode("utf-8"))
                    self.wfile.flush()
                    tick += 1
                    time.sleep(1.2)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                return
            except Exception:                                # noqa: BLE001
                return

        # --- routes -------------------------------------------------
        def do_GET(self):
            path = urllib.parse.urlparse(self.path).path
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if path in ("/", "/index.html"):
                return self._file(web_dir / "index.html", "text/html; charset=utf-8")
            if path.startswith("/static/"):
                rel = path[len("/static/"):]
                target = (web_dir / rel).resolve()
                if web_dir.resolve() not in target.parents and target != web_dir.resolve():
                    return self._json({"error": "bad path"}, 400)
                ctype = "text/plain"
                if target.suffix == ".css":
                    ctype = "text/css"
                elif target.suffix == ".js":
                    ctype = "application/javascript"
                elif target.suffix in (".png", ".jpg", ".svg", ".webp"):
                    ctype = "image/" + target.suffix.lstrip(".")
                return self._file(target, ctype)
            if path == "/api/status":
                agency = Agency(config)
                return self._json(agency.status())
            if path == "/api/agents":
                from .agents import Roster
                return self._json(Roster(config.agents_dir).summary())
            if path == "/api/skills":
                from .skills import SkillLibrary
                return self._json(SkillLibrary(config.skills_dir).summary())
            if path == "/api/tools":
                from .memory import Memory
                from .tools import ToolBox
                return self._json(ToolBox(config, memory=Memory(config.root)).describe())
            if path == "/api/runs":
                from .journal import Journal
                return self._json(Journal(config.root).list_runs(
                    limit=int(query.get("limit", ["20"])[0])))
            if path == "/api/run":
                from .journal import Journal
                run_id = query.get("id", [""])[0]
                return self._json(Journal(config.root).load(run_id))
            if path == "/api/memory":
                from .memory import Memory
                memory = Memory(config.root)
                if query.get("q"):
                    return self._json(memory.search(query["q"][0]))
                return self._json({"stats": memory.stats(),
                                   "facts": memory.facts()[-50:]})
            if path == "/api/jobs":
                from .jobs import Jobs
                jobs = Jobs(config.root)
                return self._json({"jobs": jobs.all(),
                                   "due": [j.get("name") for j in jobs.due()],
                                   "templates": sorted(TEMPLATE_NAMES)})
            if path == "/api/inbox":
                from .inbox import Inbox
                inbox = Inbox(config.inbox_file)
                return self._json({"tasks": inbox.all(), "stats": inbox.stats()})
            if path == "/api/run_status":
                job = runner.get(query.get("id", [""])[0])
                return self._json(job or {"error": "unknown job"}, 200 if job else 404)
            if path == "/api/settings":
                return self._json(config.settings_snapshot())
            if path == "/api/supervisor":
                return self._json(state_snapshot())
            if path == "/api/approvals":
                from .approvals import Approvals
                approvals = Approvals(config.root)
                return self._json({"pending": approvals.pending(),
                                   "stats": approvals.stats(),
                                   "recent": approvals.all()[-25:]})
            if path == "/api/retention":
                from .retention import survey as retention_survey
                return self._json(retention_survey(config))
            if path == "/api/throttle":
                from .throttle import LIMITER
                return self._json(LIMITER.snapshot())
            if path == "/api/setup":
                # The welcome wizard's whole world: the interview with what each
                # profile file says now, the model keys with presence only, and
                # whether it has been finished. It reads the shipped answers on
                # purpose - this workplace was built around a real person, so the
                # form opens pre-filled and she keeps, edits or replaces them.
                from . import onboarding as onboarding_mod
                from .config import PROVIDER_PRESETS, DETECT_ORDER, mask_secret
                from . import __version__ as version
                # Read the live state, not whatever was cached at boot: she may
                # have edited .env by hand, or not finished the wizard on another
                # tab, and a form that shows yesterday's answer is a lie.
                config.reload()
                state = onboarding_mod.setup_state(config.root)
                keys = []
                for name in [p for p in DETECT_ORDER if p in PROVIDER_PRESETS]:
                    _base, key_env, _style = PROVIDER_PRESETS[name]
                    if not key_env:
                        continue
                    value = config.env(key_env)
                    keys.append({"provider": name, "env": key_env,
                                 "set": bool(value),
                                 "masked": mask_secret(value) if value else ""})
                state["keys"] = keys
                state["lanes"] = [row.get("name") for row in (config.lanes() or [])]
                state["offline"] = not state["lanes"]
                state["version"] = version
                state["needs_setup"] = not state["completed"]
                return self._json(state)
            if path == "/api/insights":
                return self._json(insights(config, runner))
            if path == "/api/vault":
                from . import vault as vault_mod
                vroot = config.root / vault_mod.DEFAULT_REL
                if not vroot.is_dir():
                    return self._json({"error": "no vault"}, 404)
                report = vault_mod.analyse(str(vroot))
                state, why = vault_mod.verdict(report)
                report["state"] = state
                report["why"] = why
                return self._json(report)
            if path == "/api/quickbooks":
                from . import quickbooks
                return self._json(quickbooks.state(config))
            if path == "/api/services":
                from .services import catalog, env_name, env_names
                from .config import mask_secret
                cat = catalog()
                keys = {}
                for var in env_names():
                    value = config.env(var)
                    keys[var] = {"set": bool(value),
                                 "masked": mask_secret(value) if value else ""}
                for rows in cat.values():
                    for row in rows:
                        row["env"] = env_name(row)
                return self._json({"catalog": cat, "keys": keys})
            if path == "/api/files":
                return self._json(self._files(config))
            if path == "/api/file":
                return self._file_read(config, (query.get("path") or [""])[0])
            if path == "/api/events":
                return self._events(config, runner)
            return self._json({"error": "unknown route"}, 404)

        def do_POST(self):
            path = urllib.parse.urlparse(self.path).path
            body = self._body()
            if path == "/api/ask":
                task = (body.get("task") or "").strip()
                if not task:
                    return self._json({"error": "task required"}, 400)
                agent, brief = parse_at_agent(task, body.get("agent"), self._roster())
                job_id = runner.start(brief, mode="single", agent=agent)
                return self._json({"job": job_id})
            if path == "/api/run":
                goal = (body.get("goal") or "").strip()
                if not goal:
                    return self._json({"error": "goal required"}, 400)
                mode = str(body.get("mode") or "team").lower()
                try:
                    width = int(body.get("team_size") or 0)
                except (TypeError, ValueError):
                    width = 0
                if mode == "swarm" and width <= 0:
                    width = int(config.get("max_parallel") or 32)
                if width:
                    from .supervisor import host_ceiling
                    width = max(1, min(width, host_ceiling(), 64))
                typed_mode = bool((body.get("mode") or "").strip())
                agent, brief = parse_at_agent(goal, None, self._roster())
                if agent and not typed_mode:
                    mode, width = "single", 1        # a name means one person
                job_id = runner.start(brief, mode=mode, team_size=width or 3,
                                      agent=agent)
                return self._json({"job": job_id, "agent": agent, "mode": mode})
            if path == "/api/task":
                from .inbox import Inbox
                task = (body.get("task") or "").strip()
                if not task:
                    return self._json({"error": "task required"}, 400)
                return self._json(Inbox(config.inbox_file).add(task))
            if path == "/api/memory":
                from .memory import Memory
                fact = (body.get("fact") or "").strip()
                if not fact:
                    return self._json({"error": "fact required"}, 400)
                return self._json(Memory(config.root).remember(
                    fact, source=(body.get("source") or "teammate").strip()))
            if path == "/api/task_done":
                from .inbox import Inbox
                row = Inbox(config.inbox_file).complete(body.get("id") or "")
                return self._json(row or {"error": "unknown task"}, 200 if row else 404)
            if path == "/api/file":
                return self._file_write(config, body)
            if path == "/api/archive":
                return self._archive(config, body)
            if path == "/api/quickbooks":
                from . import quickbooks
                values = body.get("fields")
                if values is not None and not isinstance(values, dict):
                    return self._json({"error": "fields must be an object"}, 400)
                out = quickbooks.save(config, values or {})
                if not out.get("ok"):
                    return self._json(out, 400)
                return self._json(out)
            if path == "/api/quickbooks/test":
                from . import quickbooks
                return self._json(quickbooks.test(config))
            if path == "/api/service_key":
                from .services import SERVICES, env_name
                from .config import mask_secret
                wanted = (body.get("service") or "").strip()
                match = next((s for s in SERVICES if s["name"] == wanted), None)
                if match is None:
                    return self._json({"error": "unknown service"}, 404)
                if "key" not in body:
                    return self._json({"error": "key required"}, 400)
                var = env_name(match)
                # "-" is how this workplace says "clear this one", same as the
                # settings form. It clears here too rather than being stored.
                text = str(body.get("key") or "").strip()
                if text in ("-", "clear", "/clear"):
                    text = ""
                out = config.write_env({var: text})
                if var not in out.get("written", []) and var not in out.get("cleared", []):
                    return self._json({"error": "refused", "env": var}, 400)
                stored = config.env(var)
                return self._json({"ok": True, "service": match["name"], "env": var,
                                   "set": bool(stored),
                                   "masked": mask_secret(stored) if stored else ""})
            if path == "/api/job":
                from .jobs import Jobs
                name = (body.get("name") or "").strip()
                goal = (body.get("goal") or "").strip()
                if not name or not goal:
                    return self._json({"error": "name and goal required"}, 400)
                return self._json(Jobs(config.root).add(
                    name, goal, agent=body.get("agent") or None,
                    every_hours=float(body.get("every_hours") or 168)))
            if path == "/api/job_template":
                from .jobs import Jobs
                name = (body.get("template") or body.get("name") or "").strip()
                try:
                    return self._json(Jobs(config.root).add(name, "", template=name))
                except (KeyError, ValueError):
                    return self._json({"error": "unknown template"}, 400)
            if path == "/api/job_run":
                from .jobs import Jobs
                jobs = Jobs(config.root)
                job = jobs.get(body.get("name") or "")
                if not job:
                    return self._json({"error": "unknown job"}, 404)
                job_id = runner.start(job["goal"], mode=job.get("mode") or "team",
                                      agent=job.get("agent"))
                jobs.mark_run(job["name"], run_id=job_id)
                return self._json({"job": job_id, "name": job["name"]})
            if path == "/api/settings":
                payload = body.get("env") or {}
                agency = body.get("agency") or {}
                out = {"ok": True}
                if payload:
                    out["env"] = config.write_env(payload)
                for key, value in agency.items():
                    if key not in ("max_parallel", "provider", "model", "http_logs",
                                   "retention", "throttle"):
                        return self._json({"error": "setting not writable: %s" % key}, 400)
                    if key == "max_parallel":
                        try:
                            value = max(1, min(int(value), 64))
                        except (TypeError, ValueError):
                            return self._json({"error": "max_parallel must be a number"}, 400)
                    config.write_setting(key, value)
                out["settings"] = config.settings_snapshot()
                return self._json(out)
            if path == "/api/providers/probe":
                from .llm import LLM
                llm = LLM(config)
                probe = getattr(llm, "probe", None)
                if probe is None:
                    return self._json({"lanes": config.lanes()})
                return self._json({"lanes": probe()})
            if path in ("/api/approve", "/api/deny"):
                from .approvals import Approvals
                approvals = Approvals(config.root)
                ticket = str(body.get("id") or "")
                if path == "/api/approve":
                    row = approvals.approve(ticket, by="dashboard")
                else:
                    row = approvals.deny(ticket, by="dashboard",
                                         why=body.get("why") or "")
                return self._json(row or {"error": "unknown ticket"}, 200 if row else 404)
            if path == "/api/retention":
                from .retention import apply as retention_apply
                return self._json(retention_apply(config, dry_run=bool(body.get("dry_run"))))
            if path == "/api/setup/answer":
                # Only the eight questions this file knows about, and an unknown
                # one is refused rather than written: this endpoint becomes a
                # profile file, and a typo should never become one.
                from . import onboarding as onboarding_mod
                answers = body.get("answers")
                if not isinstance(answers, dict) or not answers:
                    return self._json({"error": "answers must be a non-empty object"}, 400)
                if len(answers) > 40:
                    return self._json({"error": "too many answers"}, 400)
                out = onboarding_mod.save_answers(config.root, answers)
                if out["refused"]:
                    return self._json({"error": "unknown question",
                                       "refused": out["refused"]}, 400)
                return self._json({"ok": True, **out})
            if path == "/api/setup/finish":
                from . import onboarding as onboarding_mod
                skipped = body.get("skipped") or []
                if not isinstance(skipped, list):
                    return self._json({"error": "skipped must be a list"}, 400)
                out = onboarding_mod.mark_setup_complete(config.root, skipped=skipped[:40])
                return self._json({"ok": True, **out})
            if path == "/api/run_next":
                from .inbox import Inbox
                inbox = Inbox(config.inbox_file)
                row = inbox.next_open()
                if not row:
                    return self._json({"error": "inbox empty"}, 400)
                job_id = runner.start(row["task"], mode=row.get("mode") or "single",
                                      agent=row.get("agent"))
                inbox.complete(row["id"], run_id=job_id)
                return self._json({"job": job_id, "task": row})
            return self._json({"error": "unknown route"}, 404)

    return Handler


def make_server(config, runner, web_dir, host, port):
    handler = make_handler(config, runner, web_dir)
    class Server(ThreadingHTTPServer):
        daemon_threads = True
        # Windows honours SO_REUSEADDR by letting a SECOND socket bind a port
        # that is already being served, so two instances trade answers on one
        # URL. Refuse that: a busy port should raise, and the supervisor's
        # probe then moves to the next one.
        allow_reuse_address = not sys.platform.startswith("win")
        request_queue_size = 64

        def handle_error(self, request, client_address):
            """A closed tab or a killed curl is not an error worth a traceback."""
            exc = sys.exc_info()[1]
            if isinstance(exc, (ConnectionAbortedError, ConnectionResetError,
                                BrokenPipeError, TimeoutError, ConnectionError)):
                return
            ThreadingHTTPServer.handle_error(self, request, client_address)

    httpd = Server((host, port), handler)
    STATE.update({"started": STATE.get("started") or time.time(),
                  "port": httpd.server_address[1], "host": host})
    httpd.daemon_threads = True
    httpd.request_queue_size = 64
    # A client that vanishes mid-request must not pin a thread all afternoon.
    socket_timeout = 30
    httpd.timeout = socket_timeout
    return httpd


def serve(root, port=8765, host="127.0.0.1", open_browser=False,
          stop_event=None, on_ready=None):
    """Serve until told to stop. `stop_event` lets the supervisor own the loop."""
    config = Config(root)
    web_dir = pathlib.Path(root) / "web"
    runner = Runner(config)
    httpd = make_server(config, runner, web_dir, host, port)
    url = "http://%s:%d" % (host, port)
    STATE.update({"started": STATE.get("started") or time.time(), "port": port,
                  "host": host, "stopped": False})
    print("MegHA OS dashboard: %s  (ctrl-c to stop)" % url)
    if open_browser:
        import webbrowser
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    if on_ready is not None:
        on_ready(url)
    httpd.serve_forever(poll_interval=0.4)
    httpd.server_close()
    STATE["stopped"] = True
    return httpd
