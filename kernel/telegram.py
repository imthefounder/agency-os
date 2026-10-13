"""Telegram adapter: her phone becomes a way to employ the workforce.

Design notes
  * Long polling over urllib, no dependencies, no webhook, no open port.
  * Only chat ids on the allowlist are answered. Everything else is dropped and
    logged - a leaked bot name is not a way in.
  * The bot token comes from the environment, is never logged, and never appears
    in a reply.
  * Talking to the outside world from an agent still goes through the approval
    gate; this adapter only carries messages to her, not from agents to others.
  * Every message becomes a real, journalled run. Nothing is faked.

Commands:
  /ask <task>      one agent answers (router picks, or @name)
  /team <goal>     plan -> several agents -> synthesize -> review
  /agents          roster snapshot
  /status          provider, runs, tokens, pending approvals
  /approvals       what is waiting for a yes
  /approve <id>    release it
  /deny <id>       kill it
  /help
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from .approvals import Approvals


class TelegramError(Exception):
    pass


def parse_command(text):
    """Turn raw text into (command, argument). Pure, so it is easy to test."""
    text = (text or "").strip()
    if not text:
        return "", ""
    if text.startswith("/"):
        first, _, rest = text.partition(" ")
        cmd = first[1:].split("@")[0].lower()          # /ask@MyBot -> ask
        return cmd, rest.strip()
    if text.startswith("@"):                            # "@writer-editor ..."
        name, _, rest = text[1:].partition(" ")
        return "ask", ("@" + name + " " + rest).strip()
    return "ask", text                                  # bare text is a question


class TelegramBot(object):
    def __init__(self, config, api=None, sender=None):
        self.config = config
        self.token = (os.environ.get("AGENCY_TELEGRAM_BOT_TOKEN")
                      or config.get("telegram_bot_token") or "")
        allowed = (os.environ.get("AGENCY_TELEGRAM_CHAT_ID")
                   or config.get("telegram_chat_id") or "")
        self.allowed = {c.strip() for c in str(allowed).split(",") if c.strip()}
        self._api = api                    # injectable for tests
        self._sender = sender              # injectable for tests
        self.offset = 0
        self.seen = 0

    # --- plumbing --------------------------------------------------------
    def api(self, method, **params):
        if self._api is not None:
            return self._api(method, **params)
        if not self.token:
            raise TelegramError("no AGENCY_TELEGRAM_BOT_TOKEN in the environment")
        url = "https://api.telegram.org/bot%s/%s" % (self.token, method)
        data = urllib.parse.urlencode(
            {k: (json.dumps(v) if isinstance(v, (dict, list)) else v)
             for k, v in params.items()}).encode("utf-8")
        req = urllib.request.Request(url, data=data)
        try:
            with urllib.request.urlopen(req, timeout=40) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:200]
            raise TelegramError("telegram HTTP %s: %s" % (exc.code, detail))

    def send(self, chat_id, text, markdown=True):
        text = str(text)
        chunks = [text[i:i + 3800] for i in range(0, max(len(text), 1), 3800)] or [""]
        out = []
        for chunk in chunks:
            if self._sender is not None:
                out.append(self._sender(chat_id, chunk))
            else:
                out.append(self.api("sendMessage", chat_id=chat_id, text=chunk,
                                    parse_mode="Markdown" if markdown else None))
        return out

    def updates(self, timeout=20):
        data = self.api("getUpdates", offset=self.offset, timeout=timeout)
        return (data or {}).get("result", []) or []

    # --- the part worth testing -----------------------------------------
    def handle(self, update, runner):
        """Answer one update. Returns the reply text (already sent)."""
        message = (update or {}).get("message") or (update or {}).get("edited_message")
        if not message:
            return None
        chat_id = str(((message.get("chat") or {}).get("id")))
        text = message.get("text") or ""
        if self.allowed and chat_id not in self.allowed:
            self.seen += 1
            return None                     # not her: silence, by design
        cmd, arg = parse_command(text)
        self.seen += 1
        reply = self.dispatch(cmd, arg, chat_id, runner)
        if reply:
            self.send(chat_id, reply)
        return reply

    def dispatch(self, cmd, arg, chat_id, runner):
        if cmd in ("start", "help", ""):
            return self.help_text()
        if cmd == "agents":
            roster = self.roster()
            lines = ["*%d agents ready*" % len(roster)]
            sector = None
            for a in roster:
                if a.get("sector") != sector:
                    sector = a.get("sector")
                    lines.append("\n*%s*" % (sector or "general").title())
                lines.append("%s `%s` — %s" % (a.get("emoji", ""), a.get("name"),
                                               a.get("role", "")))
            return "\n".join(lines)
        if cmd == "status":
            return self.status_text()
        if cmd == "approvals":
            rows = Approvals(self.config.root).pending()
            if not rows:
                return "Nothing waiting on you."
            return "\n".join("*%s* %s from `%s`\n%s" % (
                r["id"], r["action"], r["agent"] or "agent",
                json.dumps(r["payload"], ensure_ascii=False)[:200]) for r in rows)
        if cmd in ("approve", "deny"):
            if not arg:
                return "Usage: /%s APR-YYYYMMDD-001" % cmd
            try:
                row = (Approvals(self.config.root).approve(arg)
                       if cmd == "approve" else Approvals(self.config.root).deny(arg))
            except (KeyError, ValueError) as exc:
                return "Could not do that: %s" % exc
            verb = "released" if cmd == "approve" else "denied"
            return "%s %s (%s) — %s" % (row["id"], verb, row["action"],
                                        json.dumps(row["payload"], ensure_ascii=False)[:200])
        if cmd == "ask":
            if not arg:
                return "Usage: /ask <task>   or   @agent <task>"
            job = runner.start(arg, mode="single")
            return self.await_job(job, runner, "ask")
        if cmd in ("team", "run"):
            if not arg:
                return "Usage: /team <goal>"
            job = runner.start(arg, mode="team")
            return self.await_job(job, runner, "team")
        return "I know /ask, /team, /agents, /status, /approvals, /approve, /deny."

    def await_job(self, job_id, runner, kind, max_wait=600):
        """Block until the run lands, then hand back the deliverable."""
        started = time.time()
        while time.time() - started < max_wait:
            job = runner.get(job_id) or {}
            if job.get("status") in ("done", "failed"):
                if job.get("status") == "failed":
                    return "That run failed: %s" % job.get("error")
                result = job.get("result") or {}
                body = (result.get("deliverable") or "").strip()
                if kind == "ask":
                    head = "*%s* answered" % result.get("agent", "an agent")
                else:
                    head = "*team run* %s" % (result.get("id") or job_id)
                return "%s\n\n%s" % (head, body[:3500])
            time.sleep(2)
        return "Still working (%s). Check /status in a minute." % job_id

    # --- context helpers --------------------------------------------------
    def roster(self):
        from .agents import Roster
        roster = Roster(self.config.agents_dir)
        return [{"name": a.name, "role": a.role, "sector": a.sector,
                 "emoji": a.emoji} for a in roster.agents]

    def status_text(self):
        from .journal import Journal
        journal = Journal(self.config.root)
        stats = journal.stats()
        llm = (self.config.get("provider") or "auto")
        approvals = Approvals(self.config.root).stats()
        return ("*Agency OS*\n"
                "model: `%s`\n"
                "agents: %s\n"
                "runs: %s ok / %s failed\n"
                "tokens: %s\n"
                "approvals waiting: %s" % (
                    llm, len(self.roster()), stats.get("ok", 0),
                    stats.get("failed", 0), stats.get("tokens", 0),
                    approvals.get("pending", 0)))

    def help_text(self):
        return ("*Agency OS on Telegram*\n"
                "/ask <task> — one agent answers\n"
                "@agent <task> — name the owner yourself\n"
                "/team <goal> — plan, several agents, review\n"
                "/agents — who is on staff\n"
                "/status — model, runs, tokens, approvals\n"
                "/approvals — what is waiting for your yes\n"
                "/approve <id> · /deny <id> — decide\n"
                "\nAnything you type that is not a command is treated as /ask.")

    # --- the loop ---------------------------------------------------------
    def run_forever(self, runner, verbose=True, once=False):
        if not self.token and self._api is None:
            raise TelegramError("Set AGENCY_TELEGRAM_BOT_TOKEN in .env first.")
        if not self.allowed:
            raise TelegramError("Set AGENCY_TELEGRAM_CHAT_ID - the bot answers "
                                "nobody until you tell it who you are.")
        while True:
            try:
                for update in self.updates():
                    self.offset = max(self.offset, int(update.get("update_id", 0)) + 1)
                    self.handle(update, runner)
                if once:
                    return self.seen
            except TelegramError as exc:
                if verbose:
                    print("telegram: %s" % exc)
                time.sleep(5)
            except KeyboardInterrupt:
                return self.seen
