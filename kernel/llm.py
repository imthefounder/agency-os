"""Provider-agnostic LLM client using only urllib. Includes a deterministic
offline model so the whole workplace runs with zero keys and zero installs."""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request

from .config import Config
import threading


from .throttle import limiter_for


class LLMError(RuntimeError):
    pass


def _extract_json(text):
    """Best-effort JSON extraction from a model reply."""
    if not text:
        return None
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.+?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except ValueError:
        pass
    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        end = text.rfind(closer)
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except ValueError:
                continue
    return None


class OfflineModel:
    """Deterministic stand-in model used when no API key is configured.

    It never pretends to know facts about the world. What it does is render the
    exact *shape* the agent would produce, so the whole workplace (routing,
    memory injection, tool loop, review, transcripts, write-back) can be
    exercised and demonstrated with zero keys and zero network.
    """

    name = "agency-demo (offline)"

    SHAPES = [
        (("memo", "ic", "invest"), [
            "HEADLINE — <recommendation, one line>",
            "THE BET — <what has to be true for this to work>",
            "WHY NOW — <the change that makes this the moment>",
            "EVIDENCE FOR / AGAINST — <two columns, sourced>",
            "THE CULTURAL ANGLE — <how the network helps, or 'straight financial bet'>",
            "RISKS — <three, each falsifiable>",
            "WHAT WOULD CHANGE OUR MIND — <the falsifier>",
        ]),
        (("lp", "investor relations"), [
            "WHERE WE STAND — <fund position, one paragraph>",
            "WHAT WE DID — <investments, follow-ons, exits with dates>",
            "PORTFOLIO MOVEMENT — <moved up and moved down, honestly>",
            "THE MISSION LEDGER — <fees and carry donated, people placed>",
            "ASKS — <named and small enough to accept>",
            "READY FOR APPROVAL: no  |  UNVERIFIED: <list>",
        ]),
        (("brief", "briefing"), [
            "WHO / WHY NOW — <identity and the reason this meeting exists>",
            "LAST TIME — <what happened, or 'no record'>",
            "WHAT THEY WANT / WHAT SHE WANTS",
            "THREE QUESTIONS — <phrased as she would ask them>",
            "LANDMINES — <what could go sideways>",
            "SOURCES — <every file or URL used>",
        ]),
        (("diligence", "analyst"), [
            "MARKET — <bottom-up sizing with the arithmetic shown>",
            "COMPETITION — <real set, one line each on why they win/lose>",
            "ECONOMICS — <revenue quality, margin shape, payback>",
            "TRACTION — <what the curves mean>",
            "RISKS — <ranked, falsifiable>",
            "REFERENCES — <who to call and the question that decides it>",
        ]),
        (("triage", "inbox"), [
            "REPLY NOW — <person blocked on her>",
            "REPLY THIS WEEK — <draft attached>",
            "DELEGATE — <to which agent or teammate>",
            "DECLINE POLITELY — <two sentences she can send as-is>",
            "IGNORE — <with reason>",
        ]),
        (("critic", "review"), [
            "DOES IT ANSWER THE ASK — <quote ask, quote deliverable, where they diverge>",
            "FACTUAL INTEGRITY — <unsourced or inconsistent claims>",
            "HIDDEN ASSUMPTION — <the load-bearing one>",
            "RISK — <who gets hurt or over-committed>",
            "MUST FIX — <specific, one pass>",
        ]),
        (("research", "scout"), [
            "ANSWER — <restated as a falsifiable claim>",
            "FINDING 1..n — <claim | source | date | confidence>",
            "CONFLICTS — <where credible sources disagree>",
            "NOT FOUND — <negative results, stated>",
        ]),
        (("write", "brand", "editor", "narrative"), [
            "THE ARGUMENT — <one sentence worth remembering>",
            "THE TENSION — <what the world believes that the evidence contradicts>",
            "EVIDENCE — <specific company, number, person, sourced>",
            "THE LANDING — <what the reader does differently Monday>",
        ]),
        (("OTHERWISE",), [
            "FIRST PASS — <the artifact this agent owns, drawn from the task>",
            "STRUCTURE — <the sections it would contain>",
            "WHAT IS MISSING — <the inputs only she can supply>",
        ]),
    ]

    def complete(self, messages, **kw):
        system, user = "", ""
        for m in messages:
            if m.get("role") == "system":
                system += m.get("content", "") + "\n"
            elif m.get("role") == "user":
                user = m.get("content", "")
        agent, role = "unrouted", ""
        m = re.search(r"^AGENT:\s*([^(\n]+)(?:\(([^)]+)\))?", system, re.M)
        if m:
            agent = m.group(1).strip()
            role = (m.group(2) or "").strip().lower()
        # Only the user message is inspected: system prompts legitimately
        # mention verdicts and subtasks, and mistaking one for a JSON request
        # would return a plan where an answer was owed.
        user_up = user.upper()
        wants_plan = "SUBTASK" in user_up or "DECOMPOSE" in user_up
        wants_review = "VERDICT" in user_up or "MUST_FIX" in user_up
        want_json = wants_plan or wants_review
        if want_json:
            if wants_review and not wants_plan:
                return json.dumps({
                    "score": 7,
                    "verdict": "pass",
                    "issues": ["offline demo review: no model was called, so nothing "
                               "was fact-checked"],
                    "must_fix": [],
                    "offline": True,
                }, indent=2)
            return json.dumps({
                "offline": True,
                "subtasks": [
                    {"agent": "chief-of-staff",
                     "task": "Frame the goal and split it into owned pieces."},
                    {"agent": agent if agent != "unrouted" else "researcher",
                     "task": "Produce the first substantive pass."},
                    {"agent": "critic",
                     "task": "Attack the first pass before she sees it."},
                ],
                "why": "offline demo plan — add a model key for a real decomposition",
            }, indent=2)

        goal = user.strip().splitlines()[0][:150] if user.strip() else "(no task)"
        shape = self.SHAPES[-1][1]
        haystack = role + " " + agent
        for keys, rows in self.SHAPES[:-1]:
            if any(k in haystack for k in keys):
                shape = rows
                break
        body = "\n".join("%d. %s" % (i + 1, row) for i, row in enumerate(shape))
        return (
            "[OFFLINE DEMO — no model key configured, so no real content was generated]\n"
            "Agent: %s%s\n"
            "Task: %s\n\n"
            "SHAPE OF THIS AGENT'S OUTPUT:\n%s\n\n"
            "WHY THIS IS HERE: it proves the machine is wired end to end — the\n"
            "profile and facts were injected into this prompt, the playbook that\n"
            "matched the task was attached, this agent was chosen by the router,\n"
            "the result was criticised and transcribed, and the run wrote back to\n"
            "memory. Add any model key to .env and the same command returns real\n"
            "drafted content in this exact structure.\n"
            "NEXT STEP: add an API key (OPENAI_API_KEY, ANTHROPIC_API_KEY,\n"
            "OPENROUTER_API_KEY, DEEPSEEK_API_KEY, NVIDIA_API_KEY, GROQ_API_KEY)\n"
            "and re-run the same command."
            % (agent, (" (%s)" % role) if role else "", goal, body)
        )


class LLM:
    """Thin chat client: OpenAI-compatible everywhere except Anthropic."""

    def __init__(self, config=None, model=None, verbose=False):
        self.config = config or Config()
        self.provider, self.base_url, self.api_key, self.style, default_model = \
            self.config.detect_provider()
        self.model = model or self.config.get("model") or default_model
        self.verbose = verbose
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.offline = self.provider == "offline"
        self._offline = OfflineModel()
        self._lock = threading.Lock()          # token counters, N agents at once
        self.max_concurrent = 0                # observed, for stats and tests
        self._inflight = 0
        self.lanes = self.config.lanes() if hasattr(self.config, "lanes") else []
        self.limiter = limiter_for(self.config)   # polite under wide fan-out
        self.last_penalty = None
        if not self.lanes and self.provider != "offline":
            self.lanes = [{"name": self.provider, "base_url": self.base_url,
                           "style": self.style, "key": self.api_key,
                           "model": self.model}]
        self.lane = self.provider
        self.lane_failures = []                # honest record of what died

    # ---------------------------------------------------------------
    def complete(self, messages, *a, **kw):
        """Public entry point for every provider call. The wrapper exists so we
        can observe how many agents are talking at the same moment."""
        with self._lock:
            self._inflight += 1
            self.max_concurrent = max(self.max_concurrent, self._inflight)
        try:
            return self._complete(messages, *a, **kw)
        finally:
            with self._lock:
                self._inflight -= 1

    def _complete(self, messages, model=None, temperature=0.4, max_tokens=1600,
                 json_mode=False, timeout=120, retries=2):
        if self.offline:
            return self._offline.complete(messages)
        lanes = self.lanes or [{"name": self.provider, "base_url": self.base_url,
                                "style": self.style, "key": self.api_key,
                                "model": self.model}]
        last = None
        for index, lane in enumerate(lanes):
            self.use_lane(lane)
            # each lane carries its own model name: gpt-4o-mini means nothing
            # to Cerebras, so never send one provider's model to another
            wanted = model or lane.get("model") or self.model
            # with a spare lane waiting we do not sit on retries: try, then move
            tries = retries if len(lanes) == 1 else 0
            for attempt in range(tries + 1):
                try:
                    answer = self._request(messages, wanted, temperature,
                                           max_tokens, json_mode, timeout)
                    self.lane = lane["name"]
                    return answer
                except Exception as exc:  # network, rate limit, dead key, retired model
                    last = exc
                    if attempt < tries:
                        time.sleep(1.5 * (attempt + 1))
            if index < len(lanes) - 1:
                note = "%s: %s" % (lane["name"], str(last)[:120])
                with self._lock:
                    self.lane_failures.append(note)
                time.sleep(0.5)
        raise LLMError("every lane failed (%d tried): %s"
                       % (len(lanes), str(last)[:200]))

    def use_lane(self, lane):
        """Point the client at one provider lane."""
        self.provider = lane["name"]
        self.base_url = lane["base_url"]
        self.api_key = self.config.lane_secret(lane["name"]) or lane.get("key")
        self.style = lane["style"]
        self.model = lane.get("model") or self.model

    # ---------------------------------------------------------------
    def _request(self, messages, model, temperature, max_tokens, json_mode, timeout):
        if self.style == "anthropic":
            payload = self._anthropic_payload(messages, model, temperature,
                                              max_tokens)
            url = (self.base_url or "https://api.anthropic.com/v1").rstrip("/") + "/messages"
            headers = {
                "content-type": "application/json",
                "x-api-key": self.api_key or "",
                "anthropic-version": "2023-06-01",
            }
        else:
            payload = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if json_mode:
                payload["response_format"] = {"type": "json_object"}
            url = (self.base_url or "").rstrip("/") + "/chat/completions"
            headers = {
                "content-type": "application/json",
                "authorization": "Bearer %s" % (self.api_key or "ollama"),
            }
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        lane = getattr(self, "lane", "") or self.provider
        # A wide run is still polite: one bucket per lane, one global ceiling.
        # This is the only place a model call leaves the machine, so it is the
        # only place that needs to know about rates.
        try:
            self.limiter.acquire(lane)
        except Exception:                                   # noqa: BLE001 - never block work
            pass
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:400]
            code = int(getattr(exc, "code", 0) or 0)
            if code == 429:
                self.last_penalty = self.limiter.penalize(lane, 10.0, "HTTP 429")
            elif code >= 500:
                self.last_penalty = self.limiter.penalize(lane, 4.0, "HTTP %s" % code)
            raise LLMError("HTTP %s from %s: %s" % (exc.code, self.provider, detail))
        data = json.loads(raw)
        text, usage = self._read_response(data)
        with self._lock:
            self.calls += 1
            self.prompt_tokens += int(usage.get("prompt_tokens") or 0)
            self.completion_tokens += int(usage.get("completion_tokens") or 0)
        return text

    @staticmethod
    def _anthropic_payload(messages, model, temperature, max_tokens):
        system = "\n".join(m.get("content", "") for m in messages
                           if m.get("role") == "system")
        convo = [m for m in messages if m.get("role") != "system"]
        payload = {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": convo,
        }
        if system:
            payload["system"] = system
        return payload

    @staticmethod
    def _read_response(data):
        if isinstance(data, dict) and "content" in data and "choices" not in data:
            blocks = data.get("content") or []
            text = "".join(b.get("text", "") for b in blocks
                           if isinstance(b, dict))
            usage = data.get("usage") or {}
            return text, {
                "prompt_tokens": usage.get("input_tokens"),
                "completion_tokens": usage.get("output_tokens"),
            }
        choices = (data.get("choices") or [{}])
        msg = choices[0].get("message") or {}
        text = msg.get("content") or choices[0].get("text") or ""
        if isinstance(text, list):
            text = "".join(part.get("text", "") for part in text
                           if isinstance(part, dict))
        return text, (data.get("usage") or {})

    # ---------------------------------------------------------------
    def probe(self, timeout=30):
        """Knock on each lane's door once. Never raises - a dead lane is data.

        Used by `megha.py providers --probe` and by the dashboard's Insights
        page. It goes through _request, so it also obeys the rate limiter.
        """
        rows = []
        for lane in self.lanes:
            row = {"provider": lane["name"], "model": lane["model"],
                   "key_present": True, "key_source": lane.get("key_source", "?")}
            if self.offline:
                rows.append(row)
                continue
            started = time.time()
            try:
                self.use_lane(lane)
                reply = self._request(
                    [{"role": "user", "content": "Reply with one word: pong"}],
                    lane["model"], 0.0, 8, False, timeout)
                row.update(ok=True, ms=int((time.time() - started) * 1000),
                           reply=str(reply)[:40])
            except Exception as exc:                          # noqa: BLE001
                row.update(ok=False, error=str(exc)[:180])
            rows.append(row)
        return rows


    def complete_json(self, messages, **kw):
        raw = self.complete(messages, **kw)
        parsed = _extract_json(raw)
        return parsed, raw

    def stats(self):
        total = self.prompt_tokens + self.completion_tokens
        return {
            "provider": self.provider,
            "model": self.model,
            "calls": self.calls,
            "max_concurrent": self.max_concurrent,
            "lane": self.lane,
            "lanes": [l["name"] for l in self.lanes],
            "lane_failures": list(self.lane_failures),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": total,
            "offline": self.offline,
        }
