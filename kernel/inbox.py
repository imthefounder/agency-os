"""A file-backed task queue. Add work now, let the team pick it up later."""
from __future__ import annotations

import json
import pathlib
import time


class Inbox(object):
    def __init__(self, path):
        self.path = pathlib.Path(path)

    def _rows(self):
        if not self.path.exists():
            return []
        rows = []
        for line in self.path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
        return rows

    def _write(self, rows):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        body = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
        self.path.write_text(body + ("\n" if body else ""), encoding="utf-8",
                             newline="\n")

    def add(self, task, agent=None, mode="single", priority=3, note=""):
        rows = self._rows()
        row = {
            "id": "t%03d" % (len(rows) + 1),
            "task": task.strip(),
            "agent": agent,
            "mode": mode,
            "priority": int(priority),
            "status": "open",
            "note": note,
            "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "done": None,
            "run_id": None,
        }
        rows.append(row)
        self._write(rows)
        return row

    def all(self, status=None):
        rows = self._rows()
        if status:
            rows = [r for r in rows if r.get("status") == status]
        return sorted(rows, key=lambda r: (r.get("status") != "open",
                                           int(r.get("priority", 3)),
                                           r.get("created", ""),
                                           r.get("id", "")))

    def next_open(self):
        rows = [r for r in self.all() if r.get("status") == "open"]
        return rows[0] if rows else None

    def update(self, task_id, **fields):
        rows = self._rows()
        changed = None
        for row in rows:
            if row.get("id") == task_id:
                row.update(fields)
                changed = row
        if changed:
            self._write(rows)
        return changed

    def complete(self, task_id, run_id=None):
        return self.update(task_id, status="done", run_id=run_id,
                           done=time.strftime("%Y-%m-%d %H:%M:%S"))

    def stats(self):
        rows = self._rows()
        return {"total": len(rows),
                "open": sum(1 for r in rows if r.get("status") == "open"),
                "done": sum(1 for r in rows if r.get("status") == "done")}
