"""Run journal: every run is a folder you can read, diff and audit."""
from __future__ import annotations

import json
import pathlib
import threading
import re
import time


# One transcript file, many writer threads.
_LOCK = threading.Lock()


def slugify(text, limit=34):
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return (slug[:limit] or "run").strip("-")


class Run(object):
    def __init__(self, directory, run_id, goal, mode):
        self.dir = pathlib.Path(directory)
        self.id = run_id
        self.goal = goal
        self.mode = mode
        self.dir.mkdir(parents=True, exist_ok=True)
        self.transcript = self.dir / "transcript.jsonl"
        self.artifacts = self.dir / "artifacts"
        self.artifacts.mkdir(exist_ok=True)
        self.started = time.time()
        self.agents_used = []
        self.events = 0

    def log(self, kind, **fields):
        row = {"ts": time.strftime("%H:%M:%S"), "kind": kind}
        row.update(fields)
        with _LOCK:                    # parallel agents write to one transcript
            with self.transcript.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
            self.events += 1
        return row

    def artifact(self, name, content):
        path = self.artifacts / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(content), encoding="utf-8", newline="\n")
        self.log("artifact", name=str(name), chars=len(str(content)))
        return path

    def finish(self, status="ok", summary="", stats=None, deliverable=None,
               review=None):
        meta = {
            "id": self.id,
            "goal": self.goal,
            "mode": self.mode,
            "status": status,
            "summary": summary,
            "agents_used": sorted(set(self.agents_used)),
            "started": time.strftime("%Y-%m-%d %H:%M:%S",
                                     time.localtime(self.started)),
            "duration_s": round(time.time() - self.started, 2),
            "events": self.events,
            "stats": stats or {},
            "review": review or {},
            "deliverable": deliverable,
        }
        (self.dir / "meta.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8",
            newline="\n")
        if deliverable:
            (self.dir / "deliverable.md").write_text(str(deliverable),
                                                     encoding="utf-8", newline="\n")
        return meta


class Journal(object):
    def __init__(self, root):
        self.dir = pathlib.Path(root) / "journal"
        self.runs_dir = self.dir / "runs"
        self.agents_dir = self.dir / "agents"

    def new_run(self, goal, mode="single"):
        stamp = time.strftime("%Y%m%d-%H%M%S")
        run_id = "%s-%s" % (stamp, slugify(goal))
        return Run(self.runs_dir / run_id, run_id, goal, mode)

    def list_runs(self, limit=20):
        if not self.runs_dir.exists():
            return []
        rows = []
        for meta in sorted(self.runs_dir.glob("*/meta.json"), reverse=True):
            try:
                rows.append(json.loads(meta.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                continue
            if len(rows) >= limit:
                break
        return rows

    def load(self, run_id):
        folder = self.runs_dir / run_id
        if not folder.exists():
            for candidate in sorted(self.runs_dir.glob("*%s*" % run_id), reverse=True):
                folder = candidate
                break
        meta_path = folder / "meta.json"
        meta = {}
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        transcript = []
        tpath = folder / "transcript.jsonl"
        if tpath.exists():
            for line in tpath.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    transcript.append(json.loads(line))
                except ValueError:
                    continue
        deliverable = ""
        dpath = folder / "deliverable.md"
        if dpath.exists():
            deliverable = dpath.read_text(encoding="utf-8", errors="replace")
        return {"folder": str(folder), "meta": meta, "transcript": transcript,
                "deliverable": deliverable}

    def stats(self):
        runs = self.list_runs(limit=500)
        tokens = sum((r.get("stats") or {}).get("total_tokens", 0) or 0
                     for r in runs)
        usage = {}
        for row in runs:
            for agent in row.get("agents_used") or []:
                usage[agent] = usage.get(agent, 0) + 1
        ok = sum(1 for r in runs if r.get("status") == "ok")
        return {
            "runs": len(runs),
            "ok": ok,
            "failed": len(runs) - ok,
            "tokens": tokens,
            "agent_usage": dict(sorted(usage.items(), key=lambda kv: -kv[1])),
            "last_run": runs[0].get("started") if runs else None,
        }

    def agent_history(self, agent, limit=10):
        out = []
        for row in self.list_runs(limit=200):
            if agent in (row.get("agents_used") or []):
                out.append({"id": row.get("id"), "goal": row.get("goal"),
                            "status": row.get("status"), "when": row.get("started")})
            if len(out) >= limit:
                break
        return out
