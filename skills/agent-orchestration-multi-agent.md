---
name: agent-orchestration-multi-agent
description: "Coordinate multiple specialised agents on parallel work: role boundaries, shared state, consensus patterns, gating side effects, and failure handling."
triggers: [orchestration, multi-agent, parallel, consensus, delegation]
imported_from: SKILL.md
---
# Multi-Agent Orchestration

## Overview
Run several specialised agents on one task in parallel, then reconcile their outputs into a single decision. Useful for research, code review, planning, and risk checks.

## Instructions
- Give every agent one role and one success criterion. A role that cannot be described in a sentence is two roles.
- Pass each agent the same task brief plus its own slice of context; do not rely on hidden shared memory.
- Keep shared state immutable. Return results as messages instead of mutating a common object.
- In a concurrent loop, use atomic updates or a queue. Never do an unsynchronised read-modify-write.
- Combine outputs with a stated rule: majority vote for classification, weighted average for scores, or a synthesis agent that must cite its inputs.
- Put a gatekeeper step between agent output and any side effect. The gatekeeper checks schema, permissions, and confidence.
- Define a timeout, a retry count, and a partial-results policy for every agent before launch.
- Log each agent's input, output, latency, and cost so failures are reproducible.

## Consensus Patterns
- Voting: an odd number of independent agents, majority wins, ties escalate to a human.
- Scoring: each agent returns a score plus reasons; the aggregator recomputes from the reasons, not the score alone.
- Debate: one round of critique, then a final answer from a designated judge agent.
- Pipeline: sequential hand-off where each stage validates the previous stage's contract.

## Examples
```python
import asyncio

class Orchestrator:
    def __init__(self, agents, gate):
        self.agents = agents
        self.gate = gate

    async def run(self, task):
        results = await asyncio.gather(
            *(agent.handle(task) for agent in self.agents),
            return_exceptions=True,
        )
        valid = [r for r in results if not isinstance(r, Exception)]
        if not valid:
            raise RuntimeError("all agents failed")
        decision = self.gate.merge(valid)
        return self.gate.validate(decision)
```

## Failure Handling
- One agent failing never blocks the rest; record the failure and continue with the remaining results.
- If fewer than a quorum succeed, return a clear error instead of a low-confidence answer.
- Retry only idempotent agent calls; cap at two retries with backoff.
