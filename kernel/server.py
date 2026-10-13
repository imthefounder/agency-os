"""Local dashboard: stdlib http.server. Binds to 127.0.0.1 only.

    python3 agency.py serve            # http://127.0.0.1:8765
    python3 agency.py serve --port 9000
"""
from __future__ import annotations

import json
import pathlib
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .config import Config
from .jobs import TEMPLATES as TEMPLATE_NAMES
from .orchestrator import Agency


class Runner(object):
    """Keeps long runs off the HTTP thread so the UI stays responsive."""

    def __init__(self, config):
        self.config = config
        self.lock = threading.Lock()
        self.runs = {}

    def start(self, goal, mode="team", team_size=3, agent=None):
        job_id = "ui-%s" % time.strftime("%H%M%S")
        with self.lock:
            self.runs[job_id] = {"id": job_id, "goal": goal, "status": "running",
                                 "log": [], "result": None,
                                 "started": time.strftime("%H:%M:%S")}
            for key in list(self.runs):
                if (len(self.runs) > 12 and key != job_id
                        and self.runs[key]["status"] != "running"):
                    self.runs.pop(key, None)

        def worker():
            agency = Agency(self.config)
            agency.verbose = False
            try:
                if agent or mode == "single":
                    if agent:
                        out = agency.ask(goal, agent_name=agent)
                    else:
                        out = agency.ask(goal)
                    entry = {"status": "ok", "deliverable": out["text"],
                             "agent": out["agent"], "stats": out["stats"]}
                else:
                    entry = agency.run(goal, mode=mode, team_size=team_size)
                with self.lock:
                    self.runs[job_id]["status"] = "done"
                    self.runs[job_id]["log"] = [line for _k, line in agency.out]
                    self.runs[job_id]["result"] = entry
            except Exception as exc:  # noqa: BLE001
                with self.lock:
                    self.runs[job_id]["status"] = "failed"
                    self.runs[job_id]["error"] = "%s: %s" % (type(exc).__name__, exc)

        threading.Thread(target=worker, daemon=True).start()
        return job_id

    def get(self, job_id):
        with self.lock:
            return self.runs.get(job_id)


def make_handler(config, runner, web_dir):

    class Handler(BaseHTTPRequestHandler):
        server_version = "AgencyOS/1.0"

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
            return self._json({"error": "unknown route"}, 404)

        def do_POST(self):
            path = urllib.parse.urlparse(self.path).path
            body = self._body()
            if path == "/api/ask":
                task = (body.get("task") or "").strip()
                if not task:
                    return self._json({"error": "task required"}, 400)
                job_id = runner.start(task, mode="single", agent=body.get("agent"))
                return self._json({"job": job_id})
            if path == "/api/run":
                goal = (body.get("goal") or "").strip()
                if not goal:
                    return self._json({"error": "goal required"}, 400)
                job_id = runner.start(goal, mode=body.get("mode") or "team",
                                      team_size=int(body.get("team_size") or 3))
                return self._json({"job": job_id})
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


def serve(root, port=8765, host="127.0.0.1", open_browser=False):
    config = Config(root)
    web_dir = pathlib.Path(root) / "web"
    runner = Runner(config)
    handler = make_handler(config, runner, web_dir)
    httpd = ThreadingHTTPServer((host, port), handler)
    url = "http://%s:%d" % (host, port)
    print("Agency OS dashboard: %s  (ctrl-c to stop)" % url)
    if open_browser:
        import webbrowser
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        httpd.server_close()
    return httpd
