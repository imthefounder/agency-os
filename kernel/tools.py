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

import base64
import csv
import fnmatch
import html
import io
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import time
import urllib.request
import urllib.parse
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
        # Folders outside the workplace that a human granted on purpose. Nothing
        # outside the root is reachable until she grants it, and an agent cannot
        # grant it to itself - only `megha.py access grant` writes this.
        self.grants = self.load_grants(config.get("granted_roots"))
        self.calls = []
        self._lock = threading.Lock()          # parallel agents share one toolbox
        self.approvals = Approvals(self.root)
        self.max_concurrent = 0
        self._inflight = 0

    # --- sandbox ----------------------------------------------------
    @staticmethod
    def load_grants(raw):
        """Normalise granted_roots into {absolute path: "read"|"readwrite"}.

        Accepts either the simple list form ["C:/Users/me/Documents"] or the
        explicit map {"C:/Users/me/Documents": "read"}. A list entry grants read
        only: giving an agent the ability to overwrite files across her laptop is
        a bigger decision than letting it look, so it has to be said out loud.
        """
        grants = {}
        if isinstance(raw, dict):
            items = raw.items()
        elif isinstance(raw, (list, tuple)):
            items = [(p, "read") for p in raw]
        else:
            return grants
        for path, mode in items:
            try:
                base = pathlib.Path(str(path)).expanduser().resolve()
            except Exception:  # noqa: BLE001 - a bad grant must not crash a run
                continue
            mode = str(mode or "read").strip().lower()
            grants[str(base)] = "readwrite" if mode in ("readwrite", "write", "rw") else "read"
        return grants

    def granted(self, target, write=False):
        """The granted folder that covers this path, if a human granted one."""
        for base, mode in self.grants.items():
            try:
                target.relative_to(base)
            except ValueError:
                continue
            if write and mode != "readwrite":
                continue
            return base
        return None

    def resolve(self, path, write=False):
        raw = str(path or "").strip() or "."
        candidate = pathlib.Path(raw).expanduser()
        if not candidate.is_absolute():
            candidate = self.root / candidate
        resolved = candidate.resolve()
        try:
            resolved.relative_to(self.root)
            return resolved
        except ValueError:
            pass
        if self.granted(resolved, write=write):
            return resolved
        raise ToolError(
            "path escapes the agency root: %s. Nothing outside this folder is "
            "reachable until she grants it - `python megha.py access grant \"%s\"` "
            "(add --write to let agents change files there)."
            % (raw, pathlib.Path(raw).expanduser().parent))

    # --- registry ---------------------------------------------------
    # Anything in here leaves the machine and must carry an approved ticket.
    EXTERNAL = ("mail.send", "slack.post", "telegram.send", "http.post")

    def registry(self):
        return {
            "fs.read": (self.fs_read,
                        "Read a UTF-8 text file from the agency folder. Long files: pass "
                        "offset to page through, and check for a [truncated] marker before "
                        "reporting anything about a file's contents.",
                        {"path": "relative path", "offset": "0", "max_chars": "200000"}),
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
            "mail.list": (self.mail_list, "Read inbox headers (read-only, no ticket).",
                          {"folder": "INBOX", "limit": 20, "unread_only": False}),
            "mail.read": (self.mail_read, "Read one message (read-only, no ticket).",
                          {"uid": "imap uid", "folder": "INBOX"}),
            "calendar.events": (self.calendar_events,
                                "Upcoming events from a local .ics file.",
                                {"path": "calendar.ics", "limit": 20}),
            "inbox.digest": (self.inbox_digest,
                             "Mail plus calendar in one short read.",
                             {"limit": 20, "calendar": "calendar.ics"}),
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
            "web.search": (self.web_search,
                           "Search the web. Uses a search key when one is wired, and the "
                           "machine's own browser when there is not.",
                           {"query": "text", "count": 5}),
            "web.browse": (self.web_browse,
                           "Open a page in the machine's own browser, headless, and read "
                           "the rendered text - the pages http.get cannot read because "
                           "the text is assembled by JavaScript.",
                           {"url": "https://example.com", "max_chars": 6000}),
            "files.find": (self.files_find,
                           "Find files by name, or by what is written inside them: the "
                           "workplace, plus every folder she granted with "
                           "`megha.py access grant`.",
                           {"query": "*.pdf", "path": "", "content": False, "limit": 25}),
            "agent.create": (self.agent_create,
                             "Add a new agent to the roster so they exist for future runs.",
                             {"name": "slug", "role": "one line on what they do",
                              "sector": "command", "topics": "comma, separated",
                              "tools": "comma, separated"}),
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
        "web.search": {"q": "query", "question": "query", "term": "query",
                       "keywords": "query", "search": "query", "n": "count",
                       "limit": "count", "results": "count"},
        "web.browse": {"uri": "url", "link": "url", "address": "url",
                       "page": "url", "site": "url", "browse": "url"},
        "files.find": {"q": "query", "name": "query", "pattern": "query",
                       "glob": "query", "search": "query", "dir": "path",
                       "directory": "path", "folder": "path", "root": "path",
                       "grep": "query", "contains": "query"},
        "agent.create": {"agent": "name", "agent_name": "name", "slug": "name",
                         "job": "role", "description": "role", "purpose": "role",
                         "keywords": "topics", "triggers": "topics"},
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

    # Tools every agent may reach for whatever its own list says. memory.search
    # is the floor; web.search and agent.create check their own preconditions at
    # call time (a key, a name) and fail with an explanation, so gating them on
    # every agent's tool list would only mean nobody could find them.
    UNIVERSAL_TOOLS = ("memory.search", "web.search", "agent.create")

    def available(self, agent=None):
        names = set(self.registry())
        universal = {t for t in self.UNIVERSAL_TOOLS if t in names}
        if agent is not None and agent.tools:
            allowed = {t for t in agent.tools if t in names}
            allowed |= universal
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
    def fs_read(self, path, max_chars=MAX_READ, offset=0):
        target = self.resolve(path)
        if not target.exists():
            raise ToolError("no such file: %s" % path)
        if target.is_dir():
            raise ToolError("%s is a directory (use fs.list)" % path)
        text = target.read_text(encoding="utf-8", errors="replace")
        start = max(0, int(offset))
        return text[start:start + int(max_chars)]

    # --- widening the workplace, on her say-so ----------------------
    SEARCH_KEYS = ("BRAVE_API_KEY", "TAVILY_API_KEY", "SERPER_API_KEY")

    def search_provider(self):
        """Which web-search key is present. No key means no web search."""
        for name in self.SEARCH_KEYS:
            if self.config.env(name):
                return name, self.config.key_source(name)
        return "", ""

    def web_search(self, query, count=5):
        """Search the web - if she has given it a key to search with."""
        if not self.allow_network:
            raise ToolError("network is off (set \"allow_network\": true in agency.json)")
        provider, where = self.search_provider()
        if not provider:
            # No key wired: look it up the way a person with no account would,
            # rather than refusing. Being able to search should not depend on
            # someone having bought a search API first.
            browsed = self.web_search_browsed(query, count)
            browsed["note"] = ("no search key in .env - these results came from %s, "
                               "not from a paid provider. Add BRAVE_API_KEY, "
                               "TAVILY_API_KEY or SERPER_API_KEY for provider-ranked "
                               "results." % browsed.get("provider", "the browser"))
            return browsed
        q = str(query or "").strip()
        if not q:
            raise ToolError("web.search needs a query")
        n = max(1, min(int(count or 5), 20))
        key = self.config.env(provider)

        def _get(url, headers=None, data=None):
            req = urllib.request.Request(url, data=data, headers=headers or {})
            with urllib.request.urlopen(req, timeout=20) as fh:
                return json.loads(fh.read().decode("utf-8", "replace"))

        try:
            if provider == "BRAVE_API_KEY":
                d = _get("https://api.search.brave.com/res/v1/web/search?q=%s&count=%d"
                         % (urllib.parse.quote(q), n),
                         {"X-Subscription-Token": key, "Accept": "application/json"})
                out = [{"title": r.get("title"), "url": r.get("url"),
                        "snippet": r.get("description")}
                       for r in d.get("web", {}).get("results", [])]
            elif provider == "TAVILY_API_KEY":
                body = json.dumps({"api_key": key, "query": q,
                                   "max_results": n}).encode("utf-8")
                d = _get("https://api.tavily.com/search",
                         {"Content-Type": "application/json"}, body)
                out = [{"title": r.get("title"), "url": r.get("url"),
                        "snippet": r.get("content")} for r in d.get("results", [])]
            else:
                body = json.dumps({"q": q, "num": n}).encode("utf-8")
                d = _get("https://google.serper.dev/search",
                         {"X-API-KEY": key, "Content-Type": "application/json"}, body)
                out = [{"title": r.get("title"), "url": r.get("link"),
                        "snippet": r.get("snippet")}
                       for r in d.get("organic", [])]
        except Exception as exc:  # noqa: BLE001 - surface the provider's reason
            raise ToolError("web search failed via %s: %s" % (provider, exc))
        return {"query": q, "provider": provider, "key_source": where,
                "count": len(out), "results": out}

    # --- a browser of its own, and a look around her machine -------------
    BROWSER_CANDIDATES = (
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        "/usr/bin/google-chrome", "/usr/bin/chromium",
        "/usr/bin/chromium-browser", "/usr/bin/microsoft-edge",
    )
    TEXT_SUFFIXES = (".md", ".txt", ".csv", ".json", ".py", ".ts", ".tsx", ".js",
                     ".html", ".css", ".yml", ".yaml", ".log", ".rst", ".toml",
                     ".ini", ".sql", ".sh", ".tex")
    WALK_SKIP = (".git", "node_modules", "__pycache__", ".venv", "venv",
                 ".mypy_cache", ".pytest_cache", "site-packages", ".idea",
                 ".next", "dist", "build", "Library", "AppData")

    def browser_binary(self):
        """The browser already installed on this machine, if there is one.

        No download, no Playwright, no node: the laptop almost certainly has
        Chrome or Edge, and both will render a page and hand back the DOM from
        the command line. MEGHA_BROWSER overrides the guess.
        """
        override = self.config.env("MEGHA_BROWSER") or os.environ.get("MEGHA_BROWSER")
        for path in ([str(override)] if override else []) + list(self.BROWSER_CANDIDATES):
            try:
                if path and pathlib.Path(path).exists():
                    return path
            except OSError:                      # noqa: BLE001 - a bad path is not an error
                continue
        for name in ("google-chrome", "chromium", "chromium-browser",
                     "microsoft-edge", "brave-browser", "chrome", "msedge"):
            found = shutil.which(name)
            if found:
                return found
        return ""

    @staticmethod
    def html_to_text(markup, max_chars=6000):
        """Tags out, readable text in. Scripts and styles never survive."""
        body = re.sub(r"<script.*?</script>|<style.*?</style>|<noscript.*?</noscript>",
                      " ", str(markup or ""), flags=re.S | re.I)
        body = re.sub(r"<!--.*?-->", " ", body, flags=re.S)
        body = re.sub(r"<(br|/p|/div|/li|/h[1-6]|/tr)[^>]*>", "\n", body, flags=re.I)
        body = re.sub(r"<[^>]+>", " ", body)
        body = html.unescape(body)
        body = re.sub(r"[ \t\r\f\v]+", " ", body)
        body = re.sub(r"\n\s*\n\s*\n+", "\n\n", body)
        return body.strip()[:int(max_chars)]

    def headless_html(self, url, timeout=45, want_dom=False):
        """Render a URL in a real browser and hand back the DOM.

        A plain fetch is not enough: much of the web is assembled by
        JavaScript, so GET returns an empty shell. This drives the installed
        browser headless - the page runs exactly as she would see it - then
        returns the DOM for parsing, or the text if that is all that is wanted.
        """
        if not str(url).lower().startswith(("http://", "https://")):
            raise ToolError("only http(s) URLs")
        binary = self.browser_binary()
        if binary:
            tail = ["--disable-gpu", "--no-first-run", "--no-default-browser-check",
                    "--hide-scrollbars", "--virtual-time-budget=8000",
                    "--dump-dom", str(url)]
            for attempt in (["--headless=new"] + tail, ["--headless"] + tail):
                try:
                    proc = subprocess.run(
                        [binary] + attempt, stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL, timeout=int(timeout),
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    dom = proc.stdout.decode("utf-8", "replace")
                    if len(dom.strip()) > 200:
                        return dom if want_dom else self.html_to_text(dom, MAX_OUTPUT)
                except Exception:                # noqa: BLE001 - next shape, then fetch
                    continue
        # No browser, or it refused: a static fetch still beats nothing.
        if want_dom or not binary:
            req = urllib.request.Request(str(url), headers={"user-agent": "megha-os/1.0"})
            with urllib.request.urlopen(req, timeout=int(timeout)) as resp:
                dom = resp.read().decode("utf-8", "replace")
            return dom if want_dom else self.html_to_text(dom, MAX_OUTPUT)
        raise ToolError("the browser at %s rendered nothing for %s" % (binary, url))

    def web_browse(self, url, max_chars=6000):
        """Open a page and read it - rendered, not fetched."""
        if not self.allow_network:
            raise ToolError("network is off (set \"allow_network\": true in agency.json)")
        dom = self.headless_html(url, want_dom=True)
        text = self.html_to_text(dom, max_chars)
        title = ""
        found = re.search(r"<title[^>]*>(.*?)</title>", dom, re.S | re.I)
        if found:
            title = " ".join(html.unescape(found.group(1)).split())
        return {"url": str(url), "title": title,
                "engine": self.browser_binary() or "static fetch",
                "chars": len(text), "text": text}

    @staticmethod
    def _relevance(rows, query, limit):
        """Keep only the hits that share real words with the query, best first.

        Proximity is not relevance. A results page served from the wrong market
        or the wrong language is still a valid page full of valid links - they
        just answer a different question. The first live run of this search on
        this host asked for a venture partner by name and came back with a K-pop
        singer and a horror film, because the page was served in Chinese and the
        only word the engine matched on was "Megan".

        A hit has to share at least half the query's real words (or the single
        word, for a one-word query) across its title, snippet and address, and
        the survivors come back ordered by how many they share. If nothing
        survives, the caller moves to the next engine rather than returning
        junk under the heading "results".
        """
        terms = [t for t in re.split(r"[^0-9a-z]+", str(query or "").lower()) if len(t) > 2]
        if not terms:
            return list(rows)[:limit]
        need = 1 if len(terms) == 1 else (len(terms) + 1) // 2
        scored = []
        for row in rows:
            hay = " ".join([str(row.get("title", "")), str(row.get("snippet", "")),
                            str(row.get("url", ""))]).lower()
            hits = sum(1 for term in terms if term in hay)
            if hits >= need:
                scored.append((hits, row))
        scored.sort(key=lambda pair: -pair[0])   # stable: equal scores keep page order
        return [row for _, row in scored[:limit]]

    def _static_html(self, url, data=None, timeout=25):
        """Fetch a page over plain HTTP, announcing itself as a browser.

        Not a downgrade - faster and more honest than rendering. DuckDuckGo's
        HTML endpoint sends a plain POST the same markup it sends a browser, in
        half a second instead of twenty, and the parser then has one shape to
        deal with instead of two.
        """
        if not self.allow_network:
            raise ToolError("network is off (set \"allow_network\": true in agency.json)")
        req = urllib.request.Request(
            str(url), data=data,
            headers={"user-agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                                    "Chrome/124.0 Safari/537.36"),
                     "accept": "text/html,application/xhtml+xml",
                     "accept-language": "en-US,en;q=0.9"})
        with urllib.request.urlopen(req, timeout=int(timeout)) as resp:
            return resp.read().decode("utf-8", "replace")

    def web_search_browsed(self, query, count=5):
        """Search with no search key: a plain POST first, the browser second.

        "She can look something up" must not depend on a paid key being wired
        first, and it must not come back with the wrong answer either. Two
        engines, tried in order, and the first one that returns hits that share
        real words with the query wins.

        DuckDuckGo's HTML endpoint is first because it is the one that answers:
        a plain POST with a browser user-agent, no key, no JavaScript, ~0.5s.
        Bing through the browser is second and is genuinely useful for some
        queries, but on this host it was served pages whose *title* echoed the
        full query and whose *results* were dictionary definitions of the
        query's first word - for every query tried, over both the rendered page
        and Bing's own RSS. A page like that is not a result set; it is a
        mis-served page, which is why relevance is checked before anything is
        reported and why an engine that returns nothing usable is abandoned
        rather than quoted.
        """
        if not self.allow_network:
            raise ToolError("network is off (set \"allow_network\": true in agency.json)")
        q = str(query or "").strip()
        if not q:
            raise ToolError("web.search needs a query")
        n = max(1, min(int(count or 5), 20))
        engines = (
            ("duckduckgo", "post", "https://html.duckduckgo.com/html/",
             r'class="result__body"',
             r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
             r'class="result__snippet"[^>]*>(.*?)</a>'),
            # mkt/setlang pin the page to an English, US market: without them the
            # browser's own locale decides what web comes back, and a machine set
            # to another language answers an English query in that language.
            ("bing", "browser", "https://www.bing.com/search?q=%s&mkt=en-US&setlang=en",
             r'<li class="b_algo"',
             r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
             r'<p[^>]*class="b_lineclamp[^"]*"[^>]*>(.*?)</p>'),
        )
        tried = []
        for engine, mode, template, splitter, link_re, snip_re in engines:
            try:
                if mode == "post":
                    dom = self._static_html(template,
                                            data=urllib.parse.urlencode({"q": q}).encode())
                else:
                    dom = self.headless_html(template % urllib.parse.quote(q), want_dom=True)
            except Exception as exc:             # noqa: BLE001 - next engine
                tried.append("%s could not be reached (%s)" % (engine, type(exc).__name__))
                continue
            out, seen = [], set()
            for chunk in re.split(splitter, dom)[1:]:
                link = re.search(link_re, chunk, re.S)
                if not link:
                    continue
                url = html.unescape(urllib.parse.unquote(link.group(1)))
                wrapped = re.search(r"uddg=([^&]+)", url)
                if wrapped:
                    url = urllib.parse.unquote(wrapped.group(1))
                if "bing.com/ck/a" in url:
                    # Bing hands back a click-tracker; the real address is in
                    # the u= parameter, base64 with an a1 marker in front.
                    token = urllib.parse.parse_qs(
                        urllib.parse.urlparse(url).query).get("u", [""])[0]
                    if token.startswith("a1"):
                        padded = token[2:] + "=" * (-len(token[2:]) % 4)
                        try:
                            url = base64.urlsafe_b64decode(padded).decode("utf-8", "replace")
                        except Exception:        # noqa: BLE001 - keep the wrapper
                            pass
                if not url.startswith("http") or url in seen:
                    continue
                seen.add(url)
                snippet = re.search(snip_re, chunk, re.S)
                out.append({
                    "title": " ".join(self.html_to_text(link.group(2), 200).split()),
                    "url": url,
                    "snippet": " ".join(self.html_to_text(snippet.group(1), 300).split())
                    if snippet else ""})
                if len(out) >= n:
                    break
            raw = len(out)
            out = self._relevance(out, q, n)
            if out:
                return {"query": q, "provider": "%s (no key)" % engine,
                        "key_source": "none",
                        "engine": (self.browser_binary() or "static fetch")
                        if mode == "browser" else "duckduckgo html (static)",
                        "count": len(out), "results": out}
            tried.append("%s served a page with no results in it" % engine if not raw
                         else "%s returned %d hits, none of them matching the query"
                              % (engine, raw))
        raise ToolError(
            "no search key, and the keyless engines came back empty for %r: %s. Both "
            "endpoints limit automated queries, so the keyless path is best-effort by "
            "nature and says so rather than quoting a page that answered some other "
            "question. `megha.py web browse <url>` still reads any page you have the "
            "address for, and wiring one of %s makes search reliable."
            % (q, "; ".join(tried) or "no engine was tried", ", ".join(self.SEARCH_KEYS)))

    def search_roots(self):
        """Where she has let the workplace look: the repo, plus every grant."""
        roots = [self.root]
        for base in self.grants:
            folder = pathlib.Path(base)
            if folder.exists() and folder not in roots:
                roots.append(folder)
        return roots

    def files_find(self, query, path="", content=False, limit=25,
                   max_files=20000, max_bytes=400_000, seconds=25):
        """Find her files by name, or by what is written inside them.

        Consent is the whole design. With no grants this reads only the
        workplace folder. A folder she handed over with `megha.py access grant`
        is searched because she said so - and nothing outside those is, ever.
        """
        term = str(query or "").strip()
        if not term:
            raise ToolError("files.find needs a query: a name pattern like \"*.pdf\", "
                            "or a word to look for inside the files")
        if path:
            roots = [self.resolve(path)]
        else:
            roots = self.search_roots()
        n = max(1, min(int(limit or 25), 100))
        wildcard = any(char in term for char in "*?[")
        hits, scanned = [], 0
        deadline = time.time() + int(seconds)
        for root in roots:
            if len(hits) >= n or time.time() > deadline or scanned >= max_files:
                break
            for dirpath, dirnames, filenames in os.walk(str(root)):
                dirnames[:] = [d for d in sorted(dirnames)
                               if d not in self.WALK_SKIP and not d.startswith(".")]
                for name in sorted(filenames):
                    scanned += 1
                    if scanned > max_files or time.time() > deadline:
                        break
                    target = pathlib.Path(dirpath) / name
                    by_name = (fnmatch.fnmatch(name.lower(), term.lower()) if wildcard
                               else term.lower() in name.lower())
                    hit = None
                    if by_name:
                        hit = {"path": str(target), "name": name, "why": "name"}
                    elif content and target.suffix.lower() in self.TEXT_SUFFIXES:
                        try:
                            if target.stat().st_size <= max_bytes:
                                text = target.read_text(encoding="utf-8", errors="replace")
                                if term.lower() in text.lower():
                                    line = next((row.strip() for row in text.splitlines()
                                                 if term.lower() in row.lower()), "")
                                    hit = {"path": str(target), "name": name,
                                           "why": "content", "line": line[:200]}
                        except OSError:
                            pass
                    if hit:
                        try:
                            stat = target.stat()
                            hit["size"] = stat.st_size
                            hit["modified"] = time.strftime(
                                "%Y-%m-%d %H:%M", time.localtime(stat.st_mtime))
                        except OSError:
                            pass
                        hits.append(hit)
                        if len(hits) >= n:
                            break
        return {"query": term, "roots": [str(r) for r in roots], "scanned": scanned,
                "count": len(hits), "results": hits,
                "truncated": len(hits) >= n or scanned >= max_files
                or time.time() > deadline}

    def agent_create(self, name, role, sector="command", emoji="\u2022",
                     topics="", tools=None, tier="tactical",
                     escalates_to="chief-of-staff"):
        """Put a new agent on the roster.

        This is how she grows the workplace: describe the colleague you want and
        they exist. The file carries every field doctor requires, so an agent
        created here is indistinguishable from one that shipped.
        """
        slug = re.sub(r"[^a-z0-9]+", "-", str(name or "").strip().lower()).strip("-")
        if not slug:
            raise ToolError("agent.create needs a name")
        clean_role = " ".join(str(role or "").split())
        if not clean_role:
            raise ToolError("agent.create needs a role - one line on what they do")
        target = (self.root / "agents" / (slug + ".md")).resolve()
        if target.exists():
            raise ToolError("%s is already on the roster. Edit agents/%s.md instead, "
                            "or create them under a different name." % (slug, slug))
        self.check_write(target)
        def _csv(value, fallback):
            if isinstance(value, (list, tuple)):
                value = ", ".join(str(v) for v in value)
            parts = [p.strip() for p in str(value or "").split(",") if p.strip()]
            return ", ".join(parts) if parts else fallback
        topic_list = _csv(topics, ", ".join(
            [w for w in re.split(r"[^a-z0-9]+", clean_role.lower()) if len(w) > 3][:9]))
        tool_list = _csv(tools, "memory.search, fs.read, fs.write, fs.list")
        body = (
            "---\n"
            "name: %s\n"
            'emoji: "%s"\n'
            "role: %s\n"
            "tier: %s\n"
            "sector: %s\n"
            "topics: [%s]\n"
            "tools: [%s]\n"
            "escalates_to: %s\n"
            "model_tier: standard\n"
            "created_by: megha-os, asked for by the owner\n"
            "---\n\n"
            "# %s\n\n%s\n\n"
            "## How they work\n\n"
            "Read the brief, do the work, hand back the result. If the ask is\n"
            "unclear, say what is unclear instead of guessing.\n"
            % (slug, str(emoji or "\u2022").strip() or "\u2022", clean_role, tier,
               sector, topic_list, tool_list, escalates_to, slug, clean_role))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8", newline="\n")
        return "added to the roster: agents/%s.md - %s" % (slug, clean_role)

    def check_write(self, target):
        """Guard rail for anything an agent asks to write."""
        try:
            target.relative_to(self.root)
        except ValueError:
            # Outside the root: resolve(write=True) already proved a human
            # granted this folder for writing. The audit-trail rules below only
            # describe paths inside the workplace.
            return target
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
        target = self.check_write(self.resolve(path, write=True))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(content), encoding="utf-8", newline="\n")
        return "wrote %d chars to %s" % (len(str(content)), path)

    def fs_append(self, path, content):
        target = self.check_write(self.resolve(path, write=True))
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
        req = urllib.request.Request(str(url), headers={"user-agent": "megha-os/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8", "replace")
        body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", body, flags=re.S)
        body = re.sub(r"<[^>]+>", " ", body)
        body = re.sub(r"\s+", " ", body).strip()
        return body[:int(max_chars)]

    # --- read-only connectors (no ticket needed: nothing leaves) ---------
    def _imap(self):
        import imaplib
        host = (os.environ.get("AGENCY_IMAP_HOST") or os.environ.get("AGENCY_SMTP_HOST")
                or os.environ.get("SMTP_HOST"))
        user = (os.environ.get("AGENCY_IMAP_USER") or os.environ.get("AGENCY_SMTP_USER")
                or os.environ.get("SMTP_USER"))
        password = (os.environ.get("AGENCY_IMAP_PASS")
                    or os.environ.get("AGENCY_SMTP_PASS")
                    or os.environ.get("SMTP_PASS"))
        if not (host and user and password):
            raise ToolError("no inbox credentials in the environment "
                            "(AGENCY_IMAP_HOST/USER/PASS). Nothing was read.")
        box = imaplib.IMAP4_SSL(host, int(os.environ.get("AGENCY_IMAP_PORT") or 993))
        box.login(user, password)
        return box

    def mail_list(self, folder="INBOX", limit=20, unread_only=False):
        """Read the inbox headers. Read-only, so no approval ticket."""
        from .connectors import parse_fetch_response
        self._need_network()
        box = self._imap()
        try:
            box.select(folder, readonly=True)
            criteria = "(UNSEEN)" if unread_only else "ALL"
            status, data = box.search(None, criteria)
            if status != "OK":
                raise ToolError("imap search failed: %s" % status)
            ids = (data[0] or b"").split()[-int(limit):]
            pairs = []
            for num in ids:
                # BODY.PEEK leaves the unread flag alone - we are only looking
                status, fetched = box.fetch(num, "(BODY.PEEK[HEADER] FLAGS)")
                if status == "OK" and fetched:
                    pairs.append((num + b" " + str(fetched[0][0] or "").encode()
                                  if isinstance(fetched[0], tuple) else num,
                                  fetched[0][1] if isinstance(fetched[0], tuple) else None))
            return parse_fetch_response(pairs, limit=int(limit))
        finally:
            try:
                box.logout()
            except Exception:                                # noqa: BLE001
                pass

    def mail_read(self, uid, folder="INBOX"):
        """Read one message in full."""
        from .connectors import body_snippet
        self._need_network()
        box = self._imap()
        try:
            box.select(folder, readonly=True)
            status, fetched = box.fetch(str(uid).encode(), "(BODY.PEEK[])")
            if status != "OK" or not fetched:
                raise ToolError("no message with uid %s" % uid)
            blob = fetched[0][1] if isinstance(fetched[0], tuple) else None
            if not blob:
                raise ToolError("message %s came back empty" % uid)
            import email as _email
            msg = _email.message_from_bytes(blob)
            body = body_snippet(msg, limit=4000)
            return {"uid": uid, "from": str(msg.get("From") or ""),
                    "to": str(msg.get("To") or ""),
                    "subject": str(msg.get("Subject") or ""),
                    "date": str(msg.get("Date") or ""),
                    "body": body}
        finally:
            try:
                box.logout()
            except Exception:                                # noqa: BLE001
                pass

    def calendar_events(self, path="calendar.ics", limit=20):
        """Read upcoming events from a local .ics file (a calendar export)."""
        from .connectors import parse_ics
        target = self._safe(path)
        if not target.exists():
            raise ToolError("no calendar file at %s. Export your calendar as .ics "
                            "and drop it in the repo." % path)
        return parse_ics(target.read_text(encoding="utf-8", errors="replace"),
                         limit=int(limit))

    def inbox_digest(self, limit=20, calendar="calendar.ics"):
        """Mail plus calendar in one short read for the morning brief."""
        from .connectors import daily_digest, parse_ics
        messages = []
        notes = []
        try:
            messages = self.mail_list(limit=limit)
        except Exception as exc:                             # noqa: BLE001
            notes.append("mail: %s" % str(exc)[:120])
        events = []
        try:
            events = self.calendar_events(calendar)
        except Exception as exc:                             # noqa: BLE001
            notes.append("calendar: %s" % str(exc)[:120])
        text = daily_digest(messages, events)
        if notes:
            text += "\n\n(reduced: %s)" % "; ".join(notes)
        return text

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
                                  "user-agent": "megha-os/1.0"})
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
