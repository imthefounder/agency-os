"""Tool layer: everything an agent can actually DO, sandboxed to the repo.

Design rules:
  * A tool is a plain callable with a name, a description and a JSON arg shape.
  * Every path is resolved and confined to the agency root (no escapes).
  * Network and shell are OFF until the operator turns them on in agency.json:
        {"allow_shell": true, "allow_network": true}
  * Tool calls are executed by the kernel, never by the model directly, so the
    transcript always shows exactly what ran and what it returned.
"""
from __future__ import annotations

import csv
import io
import json
import os
import pathlib
import re
import shlex
import subprocess
import time
import urllib.request
import threading

from .approvals import Approvals

MAX_READ = 200_000
MAX_OUTPUT = 20_000


class ToolError(RuntimeError):
    pass


class ToolBox(object):
    def __init__(self, config, memory=None, outbox=None):
        self.config = config
        self.root = pathlib.Path(config.root).resolve()
        self.memory = memory
        self.outbox = pathlib.Path(outbox or (self.root / "outbox"))
        self.allow_shell = bool(config.get("allow_shell", False))
        self.allow_network = bool(config.get("allow_network", False))
        # outbox = agents may only write deliverables; repo (default) = anywhere
        # inside the agency except the audit trail and .git.
        self.write_scope = str(config.get("write_scope", "repo")).lower()
        self.protected = ("journal", ".git") if self.write_scope == "repo" else ()
        self.calls = []
        self._lock = threading.Lock()          # parallel agents share one toolbox
        self.approvals = Approvals(self.root)
        self.max_concurrent = 0
        self._inflight = 0

    # --- sandbox ----------------------------------------------------
    def resolve(self, path):
        raw = str(path or "").strip() or "."
        candidate = pathlib.Path(raw)
        if not candidate.is_absolute():
            candidate = self.root / candidate
        resolved = candidate.resolve()
        try:
            resolved.relative_to(self.root)
        except ValueError:
            raise ToolError("path escapes the agency root: %s" % raw)
        return resolved

    # --- registry ---------------------------------------------------
    # Anything in here leaves the machine and must carry an approved ticket.
    EXTERNAL = ("mail.send", "slack.post", "telegram.send", "http.post")

    def registry(self):
        return {
            "fs.read": (self.fs_read, "Read a UTF-8 text file from the agency folder.",
                        {"path": "relative path"}),
            "fs.write": (self.fs_write, "Write a text file (deliverable, note, draft).",
                         {"path": "relative path", "content": "full file text"}),
            "fs.append": (self.fs_append, "Append text to a file (logs, journals).",
                          {"path": "relative path", "content": "text"}),
            "fs.list": (self.fs_list, "List files, optionally filtered by glob.",
                        {"path": "directory", "pattern": "glob like *.md"}),
            "fs.exists": (self.fs_exists, "Check whether a path exists.", {"path": "path"}),
            "csv.summary": (self.csv_summary, "Summarize a CSV: columns, dtypes, stats.",
                            {"path": "path to csv"}),
            "json.query": (self.json_query, "Read a value out of a JSON file by dotted path.",
                           {"path": "path", "query": "a.b.0.c"}),
            "text.stats": (self.text_stats, "Word/line counts and reading time.",
                           {"text": "text or path"}),
            "time.now": (self.time_now, "Current local date/time.", {}),
            "calc": (self.calc, "Evaluate a pure arithmetic expression.", {"expr": "2*(3+4)"}),
            "mail.send": (self.mail_send, "Send an email. Needs an approved ticket.",
                          {"to": "address", "subject": "line", "body": "text",
                           "ticket": "APR-... from agency.py approvals"}),
            "slack.post": (self.slack_post, "Post to Slack. Needs an approved ticket.",
                           {"text": "message", "ticket": "APR-..."}),
            "telegram.send": (self.telegram_send, "Send Telegram. Needs an approved ticket.",
                              {"text": "message", "ticket": "APR-..."}),
            "http.post": (self.http_post, "POST to a URL. Needs an approved ticket.",
                          {"url": "https://...", "data": "body", "ticket": "APR-..."}),
            "http.get": (self.http_get, "Fetch a URL as text (needs allow_network).",
                         {"url": "https://..."}),
            "shell.run": (self.shell_run, "Run a shell command (needs allow_shell).",
                          {"command": "..."}),
            "memory.search": (self.memory_search, "Search the workplace memory.",
                              {"query": "text"}),
            "memory.remember": (self.memory_remember, "Store a durable fact with a source.",
                                {"fact": "text", "source": "where it came from"}),
        }

    # Models name arguments the way they would say them out loud. Accepting the
    # obvious aliases costs nothing and stops a run from dying on "glob".
    ALIASES = {
        "fs.read": {"file": "path", "filename": "path", "name": "path"},
        "fs.write": {"file": "path", "filename": "path", "text": "content",
                     "body": "content", "data": "content", "contents": "content"},
        "fs.append": {"file": "path", "filename": "path", "text": "content",
                      "body": "content", "data": "content"},
        "fs.list": {"glob": "pattern", "dir": "path", "directory": "path",
                    "folder": "path", "file_pattern": "pattern",
                    "filter": "pattern", "glob_pattern": "pattern"},
        "fs.exists": {"file": "path", "filename": "path"},
        "csv.summary": {"file": "path", "filename": "path", "csv": "path"},
        "json.query": {"file": "path", "filename": "path", "expr": "query",
                       "expression": "query", "pointer": "query", "key": "query"},
        "text.stats": {"path": "text", "file": "text", "content": "text"},
        "calc": {"expression": "expr", "math": "expr", "formula": "expr"},
        "http.get": {"uri": "url", "link": "url", "address": "url"},
        "shell.run": {"cmd": "command", "command_line": "command",
                      "script": "command"},
        "memory.search": {"q": "query", "question": "query", "text": "query",
                          "term": "query", "keywords": "query"},
        "memory.remember": {"note": "fact", "text": "fact", "content": "fact",
                            "source_url": "source", "from": "source"},
    }

    def normalize_args(self, name, args):
        """Map spoken-aloud argument names onto the real ones; report strays."""
        args = dict(args or {})
        aliases = self.ALIASES.get(name, {})
        renamed = {}
        for key, value in args.items():
            renamed[aliases.get(key, key)] = value
        renamed.pop("None", None)
        renamed = {k: v for k, v in renamed.items() if v is not None}
        return renamed

    def describe(self):
        return [{"name": name, "description": desc, "args": args}
                for name, (_fn, desc, args) in sorted(self.registry().items())]

    def available(self, agent=None):
        names = set(self.registry())
        if agent is not None and agent.tools:
            allowed = {t for t in agent.tools if t in names}
            allowed |= {"memory.search"} if "memory.search" in names else set()
            return sorted(allowed) if allowed else sorted(names)
        return sorted(names)

    # --- dispatch ---------------------------------------------------
    def call(self, name, args=None, agent=None):
        with self._lock:
            self._inflight += 1
            self.max_concurrent = max(self.max_concurrent, self._inflight)
        try:
            return self._call(name, args, agent)
        finally:
            with self._lock:
                self._inflight -= 1

    def _call(self, name, args=None, agent=None):
        found = self.registry().get(name)
        if not found:
            result = {"ok": False, "error": "unknown tool: %s. Available: %s"
                      % (name, ", ".join(sorted(self.registry())))}
            with self._lock:
                self.calls.append({"ts": time.strftime("%H:%M:%S"), "tool": name,
                                   "args": args, "ok": False,
                                   "error": result["error"]})
            return result
        args = self.normalize_args(name, args)
        fn, _desc, shape = found

        if name in self.EXTERNAL:
            who = getattr(agent, "name", "") or "agent"
            ticket = args.pop("ticket", None) or args.pop("approval", None)
            allowed, why = self.approvals.check(name, args, ticket)
            if not allowed:
                row = self.approvals.request(name, args, agent=who,
                                             reason=str(args.get("reason") or ""),
                                             tool=name)
                result = {"ok": False,
                          "error": "blocked: this leaves the machine (%s)" % why,
                          "approval_id": row["id"],
                          "staged": "outbox/pending/%s.json" % row["id"],
                          "to_send": "she runs: agency.py approve %s" % row["id"]}
                with self._lock:
                    self.calls.append({"ts": time.strftime("%H:%M:%S"),
                                       "tool": name, "args": args, "ok": False,
                                       "error": result["error"],
                                       "approval_id": row["id"]})
                return result
            self.approvals.consume(ticket)

        if agent is not None and agent.tools and name not in agent.tools:
            result = {"ok": False,
                      "error": "%s is not on %s's tool list. %s may use: %s"
                      % (name, agent.name, agent.name, ", ".join(agent.tools))}
        else:
            try:
                out = fn(**args)
                result = {"ok": True, "result": out}
            except TypeError as exc:
                result = {"ok": False, "error":
                          "bad arguments for %s: %s. Expected inputs: %s (got: %s)"
                          % (name, exc, shape or "none",
                             ", ".join(sorted(args)) or "nothing")}
            except Exception as exc:  # noqa: BLE001 - report, never crash a run
                result = {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc)}
        entry = {"ts": time.strftime("%H:%M:%S"), "tool": name, "args": args,
                 "ok": result.get("ok")}
        if not result.get("ok"):
            entry["error"] = result.get("error")
        self.calls.append(entry)
        return result

    # --- tools ------------------------------------------------------
    def fs_read(self, path, max_chars=MAX_READ):
        target = self.resolve(path)
        if not target.exists():
            raise ToolError("no such file: %s" % path)
        if target.is_dir():
            raise ToolError("%s is a directory (use fs.list)" % path)
        text = target.read_text(encoding="utf-8", errors="replace")
        return text[:int(max_chars)]

    def check_write(self, target):
        """Guard rail for anything an agent asks to write."""
        if self.write_scope == "outbox":
            try:
                target.relative_to(self.outbox)
            except ValueError:
                raise ToolError("write blocked: agents may only write inside outbox/ "
                                "(write_scope=outbox). Ask a human to widen it with "
                                "`agency.py config set write_scope repo`.")
        elif self.write_scope == "repo":
            for guarded in self.protected:
                guarded_path = (self.root / guarded).resolve()
                try:
                    target.relative_to(guarded_path)
                except ValueError:
                    continue
                raise ToolError("write blocked: %s/ is the audit trail, agents do not "
                                "write to it" % guarded)
        return target

    def fs_write(self, path, content):
        target = self.check_write(self.resolve(path))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(content), encoding="utf-8", newline="\n")
        return "wrote %d chars to %s" % (len(str(content)), path)

    def fs_append(self, path, content):
        target = self.check_write(self.resolve(path))
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(str(content))
        return "appended %d chars to %s" % (len(str(content)), path)

    def fs_list(self, path=".", pattern="*"):
        target = self.resolve(path)
        if not target.exists():
            raise ToolError("no such path: %s" % path)
        rows = []
        if target.is_file():
            return [str(target.name)]
        for item in sorted(target.rglob(pattern)):
            rel = item.relative_to(self.root)
            rows.append(str(rel).replace(os.sep, "/") + ("/" if item.is_dir() else ""))
            if len(rows) >= 400:
                rows.append("... (truncated)")
                break
        return rows

    def fs_exists(self, path):
        return self.resolve(path).exists()

    def csv_summary(self, path):
        target = self.resolve(path)
        text = target.read_text(encoding="utf-8", errors="replace")
        reader = csv.reader(io.StringIO(text))
        rows = [r for r in reader if r]
        if not rows:
            return {"rows": 0, "columns": []}
        header = rows[0]
        body = rows[1:]
        cols = []
        for idx, name in enumerate(header):
            values = [r[idx] for r in body if idx < len(r)]
            numeric = []
            for val in values:
                try:
                    numeric.append(float(str(val).replace(",", "").replace("$", "")))
                except ValueError:
                    pass
            info = {"column": name, "non_empty": sum(1 for v in values if str(v).strip()),
                    "sample": values[:3]}
            if numeric and len(numeric) >= max(1, len(values) // 2):
                info.update({"type": "number", "min": min(numeric),
                             "max": max(numeric),
                             "sum": round(sum(numeric), 4),
                             "mean": round(sum(numeric) / len(numeric), 4)})
            else:
                info["type"] = "text"
            cols.append(info)
        return {"rows": len(body), "columns": cols}

    def json_query(self, path, query=""):
        data = json.loads(self.resolve(path).read_text(encoding="utf-8"))
        node = data
        for part in [p for p in str(query).split(".") if p]:
            if isinstance(node, list):
                node = node[int(part)]
            elif isinstance(node, dict):
                node = node[part]
            else:
                raise ToolError("cannot descend into %s" % part)
        return node

    def text_stats(self, text):
        if isinstance(text, str) and len(text) < 500 and not text.count(" "):
            maybe = self.resolve(text)
            if maybe.exists() and maybe.is_file():
                text = maybe.read_text(encoding="utf-8", errors="replace")
        words = re.findall(r"\S+", str(text))
        return {"words": len(words), "chars": len(str(text)),
                "lines": len(str(text).splitlines()),
                "reading_time_min": round(len(words) / 220.0, 2)}

    def time_now(self):
        return {"local": time.strftime("%Y-%m-%d %H:%M:%S"),
                "weekday": time.strftime("%A"), "tz": time.strftime("%Z")}

    def calc(self, expr):
        cleaned = re.sub(r"[^0-9+\-*/().% ]", "", str(expr))
        if not cleaned.strip():
            raise ToolError("nothing to calculate")
        if "%" in cleaned:
            cleaned = cleaned.replace("%", "/100.0")
        value = eval(cleaned, {"__builtins__": {}}, {})  # noqa: S307 - sanitized
        return {"expr": expr, "value": value}

    def http_get(self, url, max_chars=6000):
        if not self.allow_network:
            raise ToolError("network is off (set \"allow_network\": true in agency.json)")
        if not str(url).lower().startswith(("http://", "https://")):
            raise ToolError("only http(s) URLs")
        req = urllib.request.Request(str(url), headers={"user-agent": "agency-os/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8", "replace")
        body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", body, flags=re.S)
        body = re.sub(r"<[^>]+>", " ", body)
        body = re.sub(r"\s+", " ", body).strip()
        return body[:int(max_chars)]

    # --- outbound (every one of these is behind the approval gate) --------
    def _need_network(self):
        if not self.allow_network:
            raise ToolError("network is off (set \"allow_network\": true in agency.json)")

    def mail_send(self, to, subject, body, reason=""):
        """SMTP send. Credentials come from the environment, never from a prompt."""
        self._need_network()
        import smtplib
        from email.message import EmailMessage

        host = os.environ.get("AGENCY_SMTP_HOST") or os.environ.get("SMTP_HOST")
        port = int(os.environ.get("AGENCY_SMTP_PORT") or os.environ.get("SMTP_PORT") or 587)
        user = os.environ.get("AGENCY_SMTP_USER") or os.environ.get("SMTP_USER")
        password = os.environ.get("AGENCY_SMTP_PASS") or os.environ.get("SMTP_PASS")
        sender = (os.environ.get("AGENCY_SMTP_FROM") or os.environ.get("SMTP_FROM")
                  or user)
        if not (host and user and password):
            raise ToolError("no SMTP credentials in the environment "
                            "(AGENCY_SMTP_HOST/USER/PASS). Nothing was sent.")
        msg = EmailMessage()
        msg["From"] = sender
        msg["To"] = str(to)
        msg["Subject"] = str(subject)
        msg.set_content(str(body))
        with smtplib.SMTP(host, port, timeout=30) as smtp:
            smtp.starttls()
            smtp.login(user, password)
            smtp.send_message(msg)
        return "sent to %s (%d chars)" % (to, len(str(body)))

    def slack_post(self, text, webhook=""):
        self._need_network()
        import urllib.request as _u
        url = (webhook or os.environ.get("AGENCY_SLACK_WEBHOOK")
               or os.environ.get("SLACK_WEBHOOK_URL") or "")
        if not url:
            raise ToolError("no Slack webhook in the environment "
                            "(AGENCY_SLACK_WEBHOOK). Nothing was posted.")
        data = json.dumps({"text": str(text)}).encode("utf-8")
        req = _u.Request(url, data=data,
                         headers={"content-type": "application/json"})
        with _u.urlopen(req, timeout=30) as resp:
            return "slack: %s" % resp.status

    def telegram_send(self, text, chat_id=""):
        self._need_network()
        import urllib.request as _u
        token = os.environ.get("AGENCY_TELEGRAM_BOT_TOKEN") or ""
        chat = (chat_id or os.environ.get("AGENCY_TELEGRAM_CHAT_ID") or "")
        if not (token and chat):
            raise ToolError("no Telegram bot token / chat id in the environment. "
                            "Nothing was sent.")
        url = "https://api.telegram.org/bot%s/sendMessage" % token
        data = json.dumps({"chat_id": chat, "text": str(text)[:4000],
                           "parse_mode": "Markdown"}).encode("utf-8")
        req = _u.Request(url, data=data, headers={"content-type": "application/json"})
        with _u.urlopen(req, timeout=30) as resp:
            return "telegram: %s" % resp.status

    def http_post(self, url, data="", reason=""):
        self._need_network()
        import urllib.request as _u
        if not str(url).lower().startswith(("http://", "https://")):
            raise ToolError("only http(s) URLs")
        body = data if isinstance(data, str) else json.dumps(data)
        req = _u.Request(str(url), data=body.encode("utf-8"),
                         headers={"content-type": "application/json",
                                  "user-agent": "agency-os/1.0"})
        with _u.urlopen(req, timeout=30) as resp:
            return "post: %s %s" % (resp.status, resp.read().decode("utf-8", "replace")[:300])

    def shell_run(self, command, timeout=60):
        if not self.allow_shell:
            raise ToolError("shell is off (set \"allow_shell\": true in agency.json)")
        parts = shlex.split(str(command))
        if not parts:
            raise ToolError("empty command")
        proc = subprocess.run(parts, cwd=str(self.root), capture_output=True,
                              text=True, timeout=timeout)
        return {"exit": proc.returncode,
                "stdout": (proc.stdout or "")[:MAX_OUTPUT],
                "stderr": (proc.stderr or "")[:4000]}

    def memory_search(self, query):
        if not self.memory:
            raise ToolError("memory is not attached")
        return [r.get("fact") for r in self.memory.search(query, limit=8)]

    def memory_remember(self, fact, source="agent"):
        if not self.memory:
            raise ToolError("memory is not attached")
        row = self.memory.remember(fact, source=source, tags=["agent-written"])
        return "remembered: %s" % row.get("fact", "")[:120]

    # --- model-facing loop -----------------------------------------
    TOOL_CALL_RE = re.compile(
        r"```(?:tool|json:tool)\s*(\{.*?\})\s*```", re.S | re.I)

    def parse_calls(self, text):
        """Find tool requests a model emitted as fenced tool-json blocks."""
        out = []
        for match in self.TOOL_CALL_RE.finditer(text or ""):
            try:
                payload = json.loads(match.group(1))
            except ValueError:
                continue
            if isinstance(payload, dict) and payload.get("tool"):
                out.append({"tool": payload.get("tool"),
                            "args": payload.get("args") or {}})
        return out
