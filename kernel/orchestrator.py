"""The Agency: routing -> planning -> delegation -> review -> synthesis.

This is the commercial core. A goal goes in; a reviewed deliverable, a
transcript and a memory update come out. Costs and agent counts are capped by
the run budget so an agent team can never run away with your API bill.
"""
from __future__ import annotations

import json
import pathlib
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from .agents import Roster
from .config import Config
from .journal import Journal
from .llm import LLM, LLMError
from .memory import Memory
from .router import Router
from .skills import SkillLibrary
from .tools import ToolBox
from . import ui

REVIEW_RUBRIC = (
    "Score the deliverable 0-10 on: (1) does it actually answer the goal, "
    "(2) is it concrete and usable as-is, (3) does it avoid invented facts. "
    "Reply with JSON: {\"score\": n, \"verdict\": \"pass\"|\"revise\", "
    "\"issues\": [..], \"must_fix\": [..]}"
)


MAX_TOOL_RESULT = 8000

TOOL_FENCE_RE = re.compile(r"```[ \t]*(?:tool|json:tool)\b.*?```", re.S | re.I)


def strip_tool_blocks(text):
    """Remove fenced tool-call blocks a model emitted as prose.

    They are a plan, not an answer. Left in a deliverable they read as work that was done.
    """
    return TOOL_FENCE_RE.sub("", text or "").strip()


def tool_result_text(result):
    """Render a tool result for the agent.

    A plain string passes through unescaped; anything longer than MAX_TOOL_RESULT is cut
    with an explicit marker and a paging hint. Never cut silently - an agent cannot report
    what it was not shown, and it cannot ask for what it does not know is missing.
    """
    if isinstance(result, dict) and set(result) <= {"ok", "result", "error"}:
        body = result.get("result", result.get("error", ""))
        text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
        if not result.get("ok"):
            text = "error: %s" % text
    else:
        text = json.dumps(result, ensure_ascii=False)
    total = len(text)
    if total > MAX_TOOL_RESULT:
        head = MAX_TOOL_RESULT * 2 // 3
        tail = MAX_TOOL_RESULT - head
        marker = ("\n... [truncated: %d of %d characters omitted. This result was cut, not "
                  "complete - for a file, page through it with fs.read offset=<n> before "
                  "reporting anything about its contents.]\n" % (total - MAX_TOOL_RESULT, total))
        text = text[:head] + marker + text[-tail:]
    return text


class Agency(object):
    def __init__(self, config=None, verbose=False, stream=None):
        self.config = config or Config()
        self.verbose = verbose
        self.out = stream or []
        self.roster = Roster(self.config.agents_dir)
        self.memory = Memory(self.config.root)
        self.skills = SkillLibrary(self.config.skills_dir)
        self.tools = ToolBox(self.config, memory=self.memory,
                             outbox=self.config.outbox_dir)
        self.journal = Journal(self.config.root)
        self.router = Router(self.roster, self.memory, self.journal.runs_dir)
        self.llm = LLM(self.config)
        self.budget = {
            "max_tokens": int(self.config.get("max_tokens_per_run", 200000)),
            # agency.json ships `max_agent_calls`; both names work so a setting
            # she edits is never silently ignored. The default fits a full
            # 39-agent swarm plus synthesis, review and one revision.
            "max_agent_calls": int(self.config.get("max_agent_calls_per_run")
                                   or self.config.get("max_agent_calls") or 96),
        }
        self._agent_calls = 0
        self._budget_lock = threading.Lock()

    # --- console ----------------------------------------------------
    def say(self, text, kind="info"):
        line = str(text)
        self.out.append((kind, line))
        if self.verbose:
            if kind == "error":
                ui.fail(line)
            elif kind == "warn":
                ui.warn(line)
            elif kind == "ok":
                ui.ok(line)
            elif kind == "step":
                ui.step(line)
            elif kind == "quiet":
                pass
            else:
                ui.bullet(line)

    # --- prompt assembly -------------------------------------------
    def build_messages(self, agent, task, extra="", history=None):
        # Both knobs are read from agency.json. They used to be hardcoded to
        # 6000/10 while the config file said 9000/12, so tuning the file did
        # nothing and the world brief was silently cut off mid-sentence.
        budget = (self.config.get("memory_chars")
                  or self.config.get("memory_budget_chars") or 6000)
        facts_n = self.config.get("context_facts") or 10
        context = self.memory.build_context(agent=agent.name, task=task,
                                            budget_chars=int(budget),
                                            facts_limit=int(facts_n))
        playbooks = self.skills.block(task)
        tools_block = ""
        if agent.tools:
            lines = ["# TOOLS YOU MAY USE",
                     "To use a tool, emit a fenced block exactly like this:",
                     "```tool",
                     '{"tool": "fs.write", "args": {"path": "outbox/x.md", "content": "..."}}',
                     "```",
                     "Available to you:"]
            registry = self.tools.registry()
            for name in self.tools.available(agent):
                desc = registry[name][1]
                lines.append("- %s: %s" % (name, desc))
            tools_block = "\n".join(lines)
        system = "\n\n".join(p for p in [agent.system_prompt(), context,
                                          playbooks, tools_block] if p)
        messages = [{"role": "system", "content": system}]
        if history:
            messages.extend(history)
        user = task if not extra else "%s\n\nCONTEXT PASSED BY YOUR COLLEAGUE:\n%s" % (task, extra)
        messages.append({"role": "user", "content": user})
        return messages

    # --- one agent turn --------------------------------------------
    def agent_turn(self, agent, task, extra="", allow_tools=True, max_tokens=1800):
        with self._budget_lock:                 # several agents may claim at once
            self._agent_calls += 1
            claimed = self._agent_calls
        if claimed > self.budget["max_agent_calls"]:
            raise RuntimeError("run budget exceeded: max_agent_calls=%s"
                               % self.budget["max_agent_calls"])
        messages = self.build_messages(agent, task, extra=extra)
        text = self.llm.complete(messages, max_tokens=max_tokens)
        rounds = 0
        tool_log = []
        while allow_tools and rounds < 3:
            calls = self.tools.parse_calls(text) if not self.llm.offline else []
            if not calls:
                break
            rounds += 1
            results = []
            for call in calls[:5]:
                name = call.get("tool")
                result = self.tools.call(name, call.get("args"), agent=agent)
                tool_log.append({"tool": name, "ok": result.get("ok")})
                self.say("tool %s -> %s" % (name, "ok" if result.get("ok") else "error"),
                         "quiet")
                results.append("RESULT %s: %s" % (name, tool_result_text(result)))
            messages.append({"role": "assistant", "content": text})
            messages.append({"role": "user",
                             "content": "TOOL RESULTS (do not repeat the request, "
                                        "use these results to finish):\n"
                                        + "\n".join(results)})
            text = self.llm.complete(messages, max_tokens=max_tokens)
        text = self.finish_without_tools(messages, text, allow_tools, max_tokens)
        return {"agent": agent.name, "text": text, "tools": tool_log}

    def finish_without_tools(self, messages, text, allow_tools, max_tokens):
        """Close the tool loop explicitly, then strip any block that survives.

        A round-limited agent still has the tool-call instruction in its context, so it will
        sometimes emit tool calls as prose on its last turn. Unexecuted tool blocks in a
        deliverable are worse than useless: they read as work that was done. Close the tools
        in words, give it one clean turn, and remove whatever remains.
        """
        if not allow_tools or self.llm.offline or not self.tools.parse_calls(text):
            return strip_tool_blocks(text)
        messages.append({"role": "assistant", "content": text})
        messages.append({"role": "user", "content": (
            "TOOLS ARE NOW CLOSED. Do not emit tool calls, tool blocks, or JSON tool "
            "requests of any kind. Write the finished answer in prose using only what you "
            "have already been shown. If you were not shown something, say so plainly "
            "rather than describing how you would go and fetch it.")})
        return strip_tool_blocks(self.llm.complete(messages, max_tokens=max_tokens))

    # --- planning ---------------------------------------------------
    def lens_task(self, agent, goal):
        """One agent's seat on a wide brief: its own angle, not the whole brief."""
        topics = ", ".join(agent.topics[:4]) if getattr(agent, "topics", None) else ""
        return ("%s\n\n--- YOUR SEAT ---\n"
                "You are %s (%s), sector: %s.\n"
                "Answer only from this seat: what you can see that the others "
                "cannot. Be specific and concrete; no preamble, no restating the "
                "brief, no \"as an AI\".%s"
                % (goal, agent.role, agent.name, agent.sector,
                   ("\nYour standing topics: %s." % topics) if topics else ""))

    def plan(self, goal, team_size=3, mode="team"):
        """Decompose a goal into subtasks assigned to the best-fitting agents.

        mode="swarm" flips the shape: instead of 2-6 subtasks, every one of the
        N best-fitting agents gets the brief from its own seat, and they all run
        at once. Breadth, not decomposition.
        """
        if mode == "swarm":
            # A wall of agents is still bounded by the machine it runs on. The
            # plan must not promise more seats than the host will carry, or a
            # later honest "36 running at once" reads as a broken promise.
            from .supervisor import host_ceiling
            want = int(team_size or self.config.get("max_parallel", 32) or 32)
            size = max(2, min(want, host_ceiling(), 64))
            picked = self.router.team(goal, size=size, floor=0.0)
            rows = [{"agent": agent.name, "task": self.lens_task(agent, goal)}
                    for agent, _score, _why in picked]
            if rows:
                return rows
        lead = self.roster.get("chief-of-staff") or (self.roster.agents[0]
                                                    if self.roster.agents else None)
        suggestions = self.router.team(goal, size=max(team_size, 3))
        roster_hint = ", ".join(a.name for a, _s, _r in suggestions)
        if lead is not None and not self.llm.offline:
            ask = ("Break this goal into 2-5 subtasks and assign each to one of "
                   "these agents: %s.\nGOAL: %s\n"
                   'Reply as JSON: {"subtasks":[{"agent":"name","task":"..."}],'
                   '"why":"one line"}' % (roster_hint, goal))
            try:
                parsed, _raw = self.llm.complete_json(
                    self.build_messages(lead, ask), max_tokens=900)
            except LLMError as exc:
                self.say("planner failed (%s) - falling back to router plan" % exc, "warn")
                parsed = None
            if isinstance(parsed, dict) and parsed.get("subtasks"):
                plan = []
                for row in parsed["subtasks"][:6]:
                    agent = self.roster.get(row.get("agent") or "")
                    if agent is None:
                        agent = self.router.route(row.get("task") or goal)[0]
                    if agent is not None:
                        plan.append({"agent": agent.name,
                                     "task": str(row.get("task") or goal)})
                if plan:
                    return plan
        plan = [{"agent": agent.name, "task": goal}
                for agent, _score, _reasons in suggestions]
        return plan or [{"agent": lead.name if lead else "unassigned", "task": goal}]

    # --- review -----------------------------------------------------
    def review(self, goal, deliverable):
        critic = self.roster.get("critic")
        if critic is None or self.llm.offline:
            return {"score": 7, "verdict": "pass", "issues": [],
                    "must_fix": [], "note": "offline/skip"}
        # The critic has to see the WHOLE deliverable. Feeding it only the first
        # 6000 chars made it report "truncated mid-sentence" on every long memo,
        # which is a defect in the review, not in the memo. Only window it if it
        # is genuinely enormous, and say so in the text so the critic can tell a
        # deliberate window from a bug.
        if len(deliverable) > 24000:
            body = ("%s\n\n[... middle omitted for length; the deliverable "
                    "continues below ...]\n\n%s"
                    % (deliverable[:16000], deliverable[-6000:]))
        else:
            body = deliverable
        try:
            parsed, raw = self.llm.complete_json(
                self.build_messages(critic,
                                    "%s\n\nGOAL: %s\n\nDELIVERABLE:\n%s"
                                    % (REVIEW_RUBRIC, goal, body)),
                max_tokens=900)
        except LLMError as exc:
            # The critic could not run, so nothing was reviewed. Reporting "pass"
            # here would put a green verdict on a deliverable no one checked —
            # the one thing a review column must never do.
            return {"score": 0, "verdict": "unreviewed",
                    "issues": ["critic unavailable: %s" % exc],
                    "must_fix": [], "critic_unavailable": True}
        if isinstance(parsed, list):
            # It read the deliverable and answered with a list. Those are notes,
            # not a verdict — keep them rather than discarding the review.
            return {"score": 0, "verdict": "unreviewed",
                    "issues": [str(x)[:300] for x in parsed][:12],
                    "must_fix": [], "critic_unavailable": True}
        if not isinstance(parsed, dict):
            # The critic answered, but not in a shape we could read. One malformed
            # reply should not mark a whole run unreviewed, so ask once more and
            # insist on the object alone.
            try:
                parsed, raw2 = self.llm.complete_json(
                    self.build_messages(critic,
                                        "%s\n\nReply with the JSON object and "
                                        "nothing else - no prose before or after "
                                        "it.\n\nGOAL: %s\n\nDELIVERABLE:\n%s"
                                        % (REVIEW_RUBRIC, goal, body)),
                    max_tokens=900)
                if isinstance(parsed, dict):
                    raw = raw2
            except LLMError:
                pass
        if not isinstance(parsed, dict):
            # Keep an excerpt of what actually came back. Without it the next
            # failure is a guess, which is how this one stayed unexplained.
            seen = " ".join((raw or "").split())[:280]
            return {"score": 0, "verdict": "unreviewed",
                    "issues": ["critic reply unparseable: %s" % (seen or "(empty)")],
                    "must_fix": [], "critic_unavailable": True}
        parsed.setdefault("score", 6)
        parsed.setdefault("verdict", "pass")
        parsed.setdefault("issues", [])
        parsed.setdefault("must_fix", [])
        return parsed

    # --- the run ----------------------------------------------------
    def run(self, goal, mode="team", team_size=3, max_revisions=1, write=False):
        self._parallel_workers = 0
        started = time.time()
        run = self.journal.new_run(goal, mode)
        run.log("goal", goal=goal, mode=mode, provider=self.llm.provider,
                offline=self.llm.offline)
        self.say("run %s" % run.id)
        outputs = []
        revisions = 0
        status = "ok"
        verdict = {}          # defined before the try so a crash still records honestly
        try:
            if mode == "single":
                agent, score, reasons = self.router.route(goal)
                if agent is None:
                    raise RuntimeError("no agents available - run `agency.py agents`")
                self.say("routed to %s %s (%s)" % (agent.emoji, agent.name,
                                                   ", ".join(reasons) or "default"))
                run.log("route", agent=agent.name, score=round(score, 2),
                        reasons=reasons)
                turn = self.agent_turn(agent, goal)
                run.agents_used.append(agent.name)
                run.log("agent", agent=agent.name, chars=len(turn["text"]),
                        tools=turn["tools"])
                outputs.append(turn)
            else:
                plan = self.plan(goal, team_size=team_size, mode=mode)
                # A wide plan needs headroom: the ceiling guards against a runaway
                # loop, not against an agent count the human just asked for.
                needed = len(plan) + 4      # rows, then synthesis, review, one revision
                if int(self.budget.get("max_agent_calls") or 0) < needed:
                    self.say("  ceiling is %s calls, this plan needs about %s: raise "
                             "max_agent_calls in Settings if it stops early"
                             % (self.budget.get("max_agent_calls"), needed), "warn")
                self.say("plan: %d subtask(s)" % len(plan))
                run.log("plan", plan=plan)
                outputs.extend(self.execute_plan(plan, goal, run))

            deliverable = strip_tool_blocks(self.synthesize(goal, outputs, run))
            verdict = self.review(goal, deliverable)
            run.log("review", score=verdict.get("score"),
                    verdict=verdict.get("verdict"),
                    issues=verdict.get("issues"))
            self.say("review: %s (score %s)" % (verdict.get("verdict"),
                                                verdict.get("score")), "quiet")
            while (verdict.get("verdict") == "revise"
                   and verdict.get("must_fix") and revisions < max_revisions):
                revisions += 1
                self.say("revision pass %d: %s" % (revisions,
                                                   "; ".join(map(str, verdict["must_fix"]))[:120]))
                owner, _s, _r = self.router.route(goal)
                owner = owner or (self.roster.agents[0] if self.roster.agents else None)
                if owner is None:
                    break
                fix_task = ("%s\n\nA reviewer rejected the draft. Fix ONLY these:\n- %s"
                            % (goal, "\n- ".join(map(str, verdict["must_fix"]))))
                turn = self.agent_turn(owner, fix_task,
                                       extra="DRAFT TO FIX:\n" + deliverable[:5000])
                run.agents_used.append(owner.name)
                run.log("revision", agent=owner.name, chars=len(turn["text"]))
                outputs.append(turn)
                deliverable = strip_tool_blocks(self.synthesize(goal, outputs, run))
                verdict = self.review(goal, deliverable)
                run.log("review", score=verdict.get("score"),
                        verdict=verdict.get("verdict"),
                        issues=verdict.get("issues"))
            deliverable = self.finalize(goal, deliverable, verdict, run)
            if write:
                path = self.config.path("outbox", "%s.md" % run.id)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(deliverable, encoding="utf-8", newline="\n")
                self.say("deliverable -> %s" % path, "ok")
            run.artifact("deliverable.md", deliverable)
            for turn in outputs:
                run.artifact("%s.md" % turn["agent"], turn["text"])
            self.learn(goal, deliverable, outputs, run)
        except Exception as exc:  # noqa: BLE001 - a run must never take the CLI down
            status = "failed"
            run.log("error", error="%s: %s" % (type(exc).__name__, exc))
            self.say("%s: %s" % (type(exc).__name__, exc), "error")
            deliverable = "RUN FAILED: %s" % exc
        stats = self.llm.stats()
        stats["duration_s"] = round(time.time() - started, 2)
        stats["agents_used"] = sorted(set(run.agents_used))
        stats["parallel_workers"] = int(getattr(self, "_parallel_workers", 0) or 0)
        # A run in which every agent failed has produced nothing, and must not be
        # filed as a success. "ok" beside an empty deliverable is exactly the kind
        # of small lie this workplace is not allowed to tell.
        if status == "ok" and not [t for t in outputs if (t.get("text") or "").strip()]:
            status = "failed"
            run.log("error", error="no agent produced output")
        if status == "ok" and getattr(self, "_partial", None):
            status = "partial"
        meta = run.finish(status=status, summary=deliverable[:400], stats=stats,
                          deliverable=deliverable, review=verdict)
        return {"run_id": run.id, "status": status, "deliverable": deliverable,
                "meta": meta, "transcript": str(run.transcript),
                "folder": str(run.dir)}

    # --- steps ------------------------------------------------------
    def execute_plan(self, plan, goal, run, max_workers=None):
        """Run the plan. Independent rows go out in parallel; the result is
        merged back in plan order so a team run is still deterministic.

        Each worker gets its own thread. Shared state (transcript, facts,
        token counters, tool log) is lock-guarded, and a row that blows up is
        recorded as a failed turn instead of taking the run down with it.
        """
        rows = []
        for row in plan:
            agent = self.roster.get(row.get("agent"))
            if agent is not None:
                rows.append((row, agent))
        if not rows:
            return []

        self._aborted = None
        self._partial = None
        workers = int(max_workers or self.config.get("max_parallel", 32) or 1)
        workers = max(1, min(workers, len(rows)))
        results = [None] * len(rows)

        def do(index, row, agent):
            self.say("  %s %s <- %s" % (agent.emoji, agent.name,
                                        str(row.get("task"))[:70]))
            try:
                turn = self.agent_turn(agent, row["task"], extra=goal)
            except Exception as exc:                        # one row, not the run
                detail = "%s: %s" % (type(exc).__name__, exc)
                results[index] = {"agent": agent.name, "text": "",
                                  "tools": [], "error": detail}
                run.log("agent_failed", agent=agent.name, task=row.get("task"),
                        error=detail)
                self.say("  %s %s failed: %s" % (agent.emoji, agent.name,
                                                 detail), "warn")
                if "budget exceeded" in str(exc):
                    if "max_tokens" in detail:
                        self._aborted = detail           # money: stop the whole run
                    else:
                        # Her ceiling. Stop, and report it as a stop: the run did
                        # not finish. What already landed is still written out.
                        self._aborted = detail
                return
            run.agents_used.append(agent.name)
            run.log("agent", agent=agent.name, task=row.get("task"),
                    chars=len(turn["text"]), tools=turn["tools"])
            results[index] = turn

        if workers == 1 or len(rows) == 1:
            for index, (row, agent) in enumerate(rows):
                do(index, row, agent)
        else:
            self.say("  %d agents in parallel (pool of %d)" % (len(rows), workers),
                     "quiet")
            with ThreadPoolExecutor(max_workers=workers,
                                    thread_name_prefix="agent") as pool:
                futures = [pool.submit(do, i, row, agent)
                           for i, (row, agent) in enumerate(rows)]
                for fut in as_completed(futures):
                    fut.result()                            # re-raises only bugs

        if self._aborted:
            raise RuntimeError(self._aborted)
        if getattr(self, "_partial", None):
            run.log("partial", reason=self._partial, completed=sum(
                1 for t in results if t and not t.get("error")))

        turns = [t for t in results if t]
        # Publish the real fan-out width with the run: the HTTP-layer gauge
        # cannot see an offline run, but the board can see its own pool.
        self._parallel_workers = max(int(workers),
                                     int(getattr(self, "_parallel_workers", 0) or 0))
        run.log("parallel", rows=len(rows), workers=workers,
                ok=sum(1 for t in turns if not t.get("error")),
                failed=sum(1 for t in turns if t.get("error")))
        return turns

    SYNTH_GROUP = 8      # contributions per reduce pass

    def _reduce(self, goal, turns, label, run):
        """One merge pass: ask the lead to fuse this batch into one section."""
        lead = self.roster.get("chief-of-staff")
        bundle = "\n\n".join("### FROM %s\n%s" % (t.get("agent"), t.get("text", ""))
                              for t in turns)
        prompt = ("GOAL: %s\n\nReduce these %d contributions into ONE section "
                  "(%s). Keep every concrete detail, number, name and decision; "
                  "drop only repetition and throat-clearing. No meta-commentary, "
                  "no \"as an AI\".\n\n%s" % (goal, len(turns), label, bundle[:11000]))
        text = strip_tool_blocks(self.llm.complete(self.build_messages(lead, prompt),
                                                    max_tokens=2200))
        run.log("reduce", label=label, inputs=len(turns), chars=len(text))
        return {"agent": "synthesis:%s" % label, "text": text, "tools": []}

    def synthesize(self, goal, outputs, run):
        """Merge the contributions. Wide runs are reduced in groups and then
        merged again, so nothing is lost to a prompt ceiling."""
        if not outputs:
            return "No agent produced output."
        if len(outputs) == 1:
            return outputs[0]["text"]
        lead = self.roster.get("chief-of-staff")
        usable = [t for t in outputs if not t.get("error") and t.get("text")]
        if not usable:
            return "No agent produced output."
        if (len(usable) > self.SYNTH_GROUP and lead is not None
                and not self.llm.offline):
            groups = [usable[i:i + self.SYNTH_GROUP]
                      for i in range(0, len(usable), self.SYNTH_GROUP)]
            partials = []
            for index, group in enumerate(groups, 1):
                try:
                    partials.append(self._reduce(
                        goal, group, "batch %d of %d" % (index, len(groups)), run))
                except LLMError as exc:
                    run.log("reduce_failed", batch=index, error=str(exc))
                    partials.append({"agent": "raw-batch-%d" % index,
                                     "text": "\n\n".join(
                                         t.get("text", "") for t in group)})
            if len(partials) == 1:
                body = partials[0]["text"]
            else:
                try:
                    body = self._reduce(goal, partials,
                                        "final merge of %d batch summaries" % len(partials),
                                        run)["text"]
                except LLMError:
                    body = "\n\n".join(p["text"] for p in partials)
            return ("# %s\n\n_MegHA OS assembled this from %d agent contributions "
                    "in %d reduce pass(es)._\n\n%s"
                    % (goal, len(usable), len(groups) + 1, body))
        bundle = "\n\n".join(
            "### FROM %s\n%s" % (t["agent"], t["text"]) for t in outputs)
        if lead is None or self.llm.offline:
            return ("# %s\n\n_MegHA OS assembled this from %d agent contributions._\n\n%s"
                    % (goal, len(outputs), bundle))
        prompt = ("GOAL: %s\n\nYour teammates produced the sections below. "
                  "Merge them into ONE deliverable that stands alone: no "
                  "meta-commentary, no \"as an AI\", no duplicated headings. "
                  "Keep every concrete detail, drop the rest.\n\n%s"
                  % (goal, bundle[:11000]))
        try:
            return self.llm.complete(self.build_messages(lead, prompt),
                                     max_tokens=2200)
        except LLMError:
            return bundle

    def finalize(self, goal, deliverable, verdict, run):
        header = (
            "> Produced by MegHA OS — run `%s`\n"
            "> goal: %s\n"
            "> review: %s (score %s/10)\n"
            "> raw transcript: journal/runs/%s/transcript.jsonl\n\n"
            % (run.id, goal, verdict.get("verdict"), verdict.get("score"), run.id)
        )
        if verdict.get("issues"):
            header += "> reviewer notes: %s\n\n" % "; ".join(
                str(i) for i in verdict["issues"][:4])
        return header + deliverable

    def learn(self, goal, deliverable, outputs, run):
        """Write-back: this is what makes run N+1 better than run N."""
        for turn in outputs:
            note = turn["text"].strip().replace("\n", " ")[:220]
            if note:
                self.memory.note(turn["agent"], "handled: %s" % goal[:120],
                                 kind="run")
        facts = []
        for line in deliverable.splitlines():
            low = line.lower()
            if any(k in low for k in ("decided", "decision:", "next step",
                                      "owner:", "deadline:", "she prefers",
                                      "preference:")):
                facts.append(line.strip("-* ").strip())
        for fact in facts[:5]:
            self.memory.remember(fact, source="run:%s" % run.id,
                                 tags=["run-derived"], agent="memory-keeper")
        if facts:
            self.say("memory: %d fact(s) written back" % min(5, len(facts)),
                     "quiet")
        return facts

    # --- convenience -------------------------------------------------
    def ask(self, task, agent_name=None, journal=True, write=False):
        """One agent, one answer. Journalled like every other run: an answer
        nobody can audit is an answer nobody should act on."""
        started = time.time()
        if agent_name:
            agent = self.roster.get(agent_name)
            if agent is None:
                raise RuntimeError("no agent named %s" % agent_name)
            score, reasons = 0.0, ["directed by name"]
        else:
            agent, score, reasons = self.router.route(task)
        if agent is None:
            raise RuntimeError("no agents in the roster")

        run = self.journal.new_run(task, "ask") if journal else None
        if run is not None:
            run.log("goal", goal=task, mode="ask", provider=self.llm.provider,
                    offline=self.llm.offline)
            run.log("route", agent=agent.name, score=round(score, 2),
                    reasons=reasons)
        turn = self.agent_turn(agent, task)
        stats = self.llm.stats()
        stats["duration_s"] = round(time.time() - started, 2)
        stats["agents_used"] = [agent.name]
        stats["parallel_workers"] = int(getattr(self, "_parallel_workers", 0) or 0)
        result = {"agent": agent.name, "text": turn["text"], "tools": turn["tools"],
                  "stats": stats}
        if run is not None:
            run.agents_used.append(agent.name)
            run.log("agent", agent=agent.name, chars=len(turn["text"]),
                    tools=turn["tools"])
            run.artifact("deliverable.md", turn["text"])
            run.artifact("%s.md" % agent.name, turn["text"])
            if write:
                path = self.config.path("outbox", "%s.md" % run.id)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(turn["text"], encoding="utf-8", newline="\n")
                result["artifact"] = str(path)
            run.finish(status="ok", summary=turn["text"][:400], stats=stats,
                       deliverable=turn["text"],
                       review={"verdict": "not reviewed",
                               "score": None,
                               "note": "a single-answer ask is not put through "
                                       "the critic; use `run` for that"})
            self.learn(task, turn["text"], [turn], run)
            result["run_id"] = run.id
            result["transcript"] = str(run.transcript)
            result["folder"] = str(run.dir)
        return result

    def status(self):
        return {
            "roster": len(self.roster.agents),
            "roster_errors": self.roster.errors,
            "skills": len(self.skills.skills),
            "memory": self.memory.stats(),
            "journal": self.journal.stats(),
            "provider": self.llm.stats(),
            "tools": len(self.tools.registry()),
        }
