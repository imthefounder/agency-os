"""Recurring work: the daily brief, the weekly pipeline sweep, the Monday memo.

Jobs are declarative (jobs.json). Nothing runs in the background unless you ask
for it: `agency.py jobs due` is the tick you can point cron / Task Scheduler at.
"""
from __future__ import annotations

import json
import pathlib
import time

TEMPLATES = {
    "morning-brief": {
        "name": "morning-brief",
        "agent": "chief-of-staff",
        "mode": "single",
        "goal": "Write today's brief: what needs her attention first, what is "
                "waiting on someone else, and the single highest-leverage move.",
        "every_hours": 24,
    },
    "pipeline-sweep": {
        "name": "pipeline-sweep",
        "agent": "fund-ops",
        "mode": "single",
        "goal": "Sweep the deal pipeline: what moved, what stalled, what needs a "
                "nudge this week.",
        "every_hours": 168,
    },
    "lp-update": {
        "name": "lp-update",
        "agent": "lp-relations",
        "mode": "single",
        "goal": "Draft the next LP update: fund activity, portfolio wins, asks.",
        "every_hours": 720,
    },
    "inbox-triage": {
        "name": "inbox-triage",
        "agent": "inbox-triage",
        "mode": "single",
        "goal": "Triage today's inbound: reply-now, schedule, delegate, ignore.",
        "every_hours": 24,
    },
}


class Jobs(object):
    def __init__(self, root):
        self.path = pathlib.Path(root) / "jobs.json"
        if not self.path.exists():
            self.path.write_text(json.dumps({"jobs": []}, indent=2),
                                 encoding="utf-8", newline="\n")

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {"jobs": []}
        if isinstance(data, list):
            data = {"jobs": data}
        data.setdefault("jobs", [])
        return data

    def _save(self, data):
        self.path.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                             encoding="utf-8", newline="\n")

    def all(self):
        return self._load()["jobs"]

    def add(self, name, goal, agent=None, mode="single", every_hours=24,
            enabled=True, template=None):
        data = self._load()
        if template:
            base = dict(TEMPLATES.get(template, {}))
            base.update({"name": name or template, "goal": goal or base.get("goal", "")})
            job = base
        else:
            job = {"name": name, "goal": goal, "agent": agent, "mode": mode}
            job["every_hours"] = float(every_hours)
        job.setdefault("id", "j%03d" % (len(data["jobs"]) + 1))
        job["enabled"] = bool(enabled)
        job["last_run"] = None
        job["runs"] = 0
        data["jobs"].append(job)
        self._save(data)
        return job

    def remove(self, name):
        data = self._load()
        before = len(data["jobs"])
        data["jobs"] = [j for j in data["jobs"] if j.get("name") != name]
        self._save(data)
        return before - len(data["jobs"])

    def due(self, now=None):
        now = now or time.time()
        out = []
        for job in self.all():
            if not job.get("enabled", True):
                continue
            last = job.get("last_run")
            every = float(job.get("every_hours") or 24) * 3600
            if not last:
                out.append(job)
                continue
            try:
                stamp = time.mktime(time.strptime(last, "%Y-%m-%d %H:%M:%S"))
            except ValueError:
                out.append(job)
                continue
            if now - stamp >= every:
                out.append(job)
        return out

    def mark_run(self, name, run_id=None):
        data = self._load()
        for job in data["jobs"]:
            if job.get("name") == name:
                job["last_run"] = time.strftime("%Y-%m-%d %H:%M:%S")
                job["runs"] = int(job.get("runs") or 0) + 1
                job["last_run_id"] = run_id
        self._save(data)
