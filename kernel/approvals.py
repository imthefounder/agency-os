"""The outbound gate.

Every action that leaves this machine - a sent email, a posted message, an
outbound HTTP write - has to carry an approved ticket. The rule lives here in
code, not in a prompt an agent could talk itself out of.

Flow:
  1. An agent asks to send something.
  2. No ticket? The payload is written to outbox/pending/<id>.json and the agent
     gets a refusal that names the approval id.
  3. She reads it, runs `agency.py approve <id>`.
  4. Only then can the same payload be sent, once. Tickets are single use and
     bound to a digest of the exact payload.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import threading
import time

_LOCK = threading.RLock()


def digest(action, payload):
    """Stable fingerprint of exactly what would go out."""
    blob = json.dumps({"action": action, "payload": payload},
                      sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:20]


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


class Approvals(object):
    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.file = self.root / "outbox" / "approvals.jsonl"
        self.pending_dir = self.root / "outbox" / "pending"
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.pending_dir.mkdir(parents=True, exist_ok=True)

    # --- storage ---------------------------------------------------------
    def all(self):
        if not self.file.exists():
            return []
        rows = []
        for line in self.file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
        return rows

    def _append(self, row):
        with _LOCK:
            with self.file.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
        return row

    def _rewrite(self, rows):
        with _LOCK:
            tmp = self.file.with_suffix(".tmp")
            tmp.write_text("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n"
                                   for r in rows), encoding="utf-8", newline="\n")
            tmp.replace(self.file)

    # --- lifecycle -------------------------------------------------------
    def next_id(self):
        stamp = time.strftime("%Y%m%d")
        taken = [r["id"] for r in self.all() if r["id"].startswith("APR-" + stamp)]
        return "APR-%s-%03d" % (stamp, len(taken) + 1)

    def request(self, action, payload, agent="", reason="", tool=""):
        row = {
            "id": self.next_id(),
            "ts": _now(),
            "action": action,
            "tool": tool or action,
            "agent": agent,
            "reason": reason,
            "payload": payload,
            "digest": digest(action, payload),
            "status": "pending",
            "decided_at": None,
            "decided_by": None,
            "note": "",
        }
        self._append(row)
        target = self.pending_dir / ("%s.json" % row["id"])
        target.write_text(json.dumps({"action": action, "payload": payload,
                                      "agent": agent, "reason": reason},
                                     indent=2, ensure_ascii=False, default=str),
                          encoding="utf-8", newline="\n")
        return row

    def get(self, approval_id):
        for row in self.all():
            if row["id"] == approval_id:
                return row
        return None

    def decide(self, approval_id, approved, by="her", note=""):
        rows = self.all()
        hit = None
        for row in rows:
            if row["id"] == approval_id:
                if row["status"] != "pending":
                    raise ValueError("%s is already %s" % (approval_id, row["status"]))
                row["status"] = "approved" if approved else "denied"
                row["decided_at"] = _now()
                row["decided_by"] = by
                row["note"] = note
                hit = row
                break
        if hit is None:
            raise KeyError("no such approval: %s" % approval_id)
        self._rewrite(rows)
        return hit

    def approve(self, approval_id, by="her", note=""):
        return self.decide(approval_id, True, by=by, note=note)

    def deny(self, approval_id, by="her", note=""):
        return self.decide(approval_id, False, by=by, note=note)

    # --- the gate --------------------------------------------------------
    def check(self, action, payload, ticket=None):
        """Can this payload go out? Returns (allowed: bool, reason: str)."""
        want = digest(action, payload)
        if not ticket:
            return False, "no approval ticket"
        row = self.get(str(ticket))
        if row is None:
            return False, "unknown approval %s" % ticket
        if row["status"] == "denied":
            return False, "%s was denied" % ticket
        if row["status"] != "approved":
            return False, "%s is still pending" % ticket
        if row["digest"] != want:
            return False, ("%s was approved for a different payload - re-request"
                           % ticket)
        return True, "approved by %s" % (row.get("decided_by") or "her")

    def consume(self, ticket):
        """A ticket is good for one send."""
        rows = self.all()
        for row in rows:
            if row["id"] == ticket:
                row["status"] = "used"
                row["used_at"] = _now()
        self._rewrite(rows)

    def pending(self):
        return [r for r in self.all() if r["status"] == "pending"]

    def stats(self):
        rows = self.all()
        counts = {}
        for row in rows:
            counts[row["status"]] = counts.get(row["status"], 0) + 1
        return {"total": len(rows), "counts": counts,
                "pending": len([r for r in rows if r["status"] == "pending"])}
