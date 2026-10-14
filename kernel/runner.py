"""One execution engine for every interface.

The CLI runs a goal inline. The dashboard and the Telegram bot both hand work
to this Runner so a long run never blocks the thing she is typing into.
"""
from __future__ import annotations

import threading
import time

from .orchestrator import Agency


class Runner(object):
    def __init__(self, config, keep=12):
        self.config = config
        self.lock = threading.Lock()
        self.runs = {}
        self.keep = keep

    def start(self, goal, mode="team", team_size=3, agent=None, prefix="job"):
        job_id = "%s-%s-%03d" % (prefix, time.strftime("%H%M%S"),
                                 len(self.runs) % 1000)
        with self.lock:
            self.runs[job_id] = {"id": job_id, "goal": goal, "mode": mode,
                                 "status": "running", "log": [], "result": None,
                                 "started": time.strftime("%H:%M:%S"),
                                 "started_ts": time.time()}
            for key in list(self.runs):
                if (len(self.runs) > self.keep and key != job_id
                        and self.runs[key]["status"] != "running"):
                    self.runs.pop(key, None)

        def worker():
            agency = Agency(self.config)
            agency.verbose = False
            try:
                if agent or mode == "single":
                    out = (agency.ask(goal, agent_name=agent) if agent
                           else agency.ask(goal))
                    entry = {"status": "ok", "deliverable": out["text"],
                             "agent": out["agent"], "stats": out["stats"],
                             "run_id": out.get("run_id"),
                             "transcript": out.get("transcript")}
                else:
                    entry = agency.run(goal, mode=mode, team_size=team_size)
                with self.lock:
                    self.runs[job_id]["status"] = "done"
                    self.runs[job_id]["log"] = [line for _k, line in agency.out]
                    self.runs[job_id]["result"] = entry
            except Exception as exc:                      # noqa: BLE001
                with self.lock:
                    self.runs[job_id]["status"] = "failed"
                    self.runs[job_id]["error"] = "%s: %s" % (type(exc).__name__, exc)
                    self.runs[job_id]["log"] = [line for _k, line in agency.out]

        threading.Thread(target=worker, daemon=True,
                         name="runner-%s" % job_id).start()
        return job_id

    def get(self, job_id):
        with self.lock:
            row = self.runs.get(job_id)
            return dict(row) if row else None

    def wait(self, job_id, timeout=900, interval=2.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            row = self.get(job_id) or {}
            if row.get("status") in ("done", "failed"):
                return row
            time.sleep(interval)
        return self.get(job_id)

    def recent(self, limit=8):
        """Most recent jobs, newest first - what the dashboard's live feed shows."""
        with self.lock:
            rows = [dict(r) for r in self.runs.values()]
        rows.sort(key=lambda r: r.get("started_ts") or 0, reverse=True)
        for row in rows:
            row["log"] = (row.get("log") or [])[-6:]
        return rows[:limit]

    def active(self):
        with self.lock:
            return [r for r in self.runs.values() if r["status"] == "running"]
