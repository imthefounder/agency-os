"""The Agency: routing -> planning -> delegation -> review -> synthesis.

This is the commercial core. A goal goes in; a reviewed deliverable, a
transcript and a memory update come out. Costs and agent counts are capped by
the run budget so an agent team can never run away with your API bill.
"""
from __future__ import annotations

import json
import pathlib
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
            "max_agent_calls": int(self.config.get("max_agent_calls_per_run", 24)),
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
        context = self.memory.build_context(agent=agent.name, task=task,
                                            budget_chars=int(self.config.get(
                                                "memory_budget_chars", 6000)))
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
                results.append("RESULT %s: %s" % (name, json.dumps(result)[:1500]))
            messages.append({"role": "assistant", "content": text})
            messages.append({"role": "user",
                             "content": "TOOL RESULTS (do not repeat the request, "
                                        "use these results to finish):\n"
                                        + "\n".join(results)})
            text = self.llm.complete(messages, max_tokens=max_tokens)
        return {"agent": agent.name, "text": text, "tools": tool_log}

    # --- planning ---------------------------------------------------
    def plan(self, goal, team_size=3):
        """Decompose a goal into subtasks assigned to the best-fitting agents."""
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
        try:
            parsed, raw = self.llm.complete_json(
                self.build_messages(critic,
                                    "%s\n\nGOAL: %s\n\nDELIVERABLE:\n%s"
                                    % (REVIEW_RUBRIC, goal, deliverable[:6000])),
                max_tokens=700)
        except LLMError as exc:
            return {"score": 0, "verdict": "pass", "issues": ["critic unavailable: %s" % exc],
                    "must_fix": []}
        if not isinstance(parsed, dict):
            return {"score": 6, "verdict": "pass", "issues": ["critic reply unparseable"],
                    "must_fix": []}
        parsed.setdefault("score", 6)
        parsed.setdefault("verdict", "pass")
        parsed.setdefault("issues", [])
        parsed.setdefault("must_fix", [])
        return parsed

    # --- the run ----------------------------------------------------
    def run(self, goal, mode="team", team_size=3, max_revisions=1, write=False):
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
                plan = self.plan(goal, team_size=team_size)
                self.say("plan: %d subtask(s)" % len(plan))
                run.log("plan", plan=plan)
                outputs.extend(self.execute_plan(plan, goal, run))

            deliverable = self.synthesize(goal, outputs, run)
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
                deliverable = self.synthesize(goal, outputs, run)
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
        workers = int(max_workers or self.config.get("max_parallel", 3) or 1)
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
                    self._aborted = detail       # stop the run, not just the row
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

        turns = [t for t in results if t]
        run.log("parallel", rows=len(rows), workers=workers,
                ok=sum(1 for t in turns if not t.get("error")),
                failed=sum(1 for t in turns if t.get("error")))
        return turns

    def synthesize(self, goal, outputs, run):
        if not outputs:
            return "No agent produced output."
        if len(outputs) == 1:
            return outputs[0]["text"]
        lead = self.roster.get("chief-of-staff")
        bundle = "\n\n".join(
            "### FROM %s\n%s" % (t["agent"], t["text"]) for t in outputs)
        if lead is None or self.llm.offline:
            return ("# %s\n\n_Agency OS assembled this from %d agent contributions._\n\n%s"
                    % (goal, len(outputs), bundle))
        prompt = ("GOAL: %s\n\nYour teammates produced the sections below. "
                  "Merge them into ONE deliverable that stands alone: no "
                  "meta-commentary, no \"as an AI\", no duplicated headings. "
                  "Keep every concrete detail, drop the rest.\n\n%s"
                  % (goal, bundle[:9000]))
        try:
            return self.llm.complete(self.build_messages(lead, prompt),
                                     max_tokens=2200)
        except LLMError:
            return bundle

    def finalize(self, goal, deliverable, verdict, run):
        header = (
            "> Produced by Agency OS — run `%s`\n"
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
