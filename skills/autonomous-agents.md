---
name: autonomous-agents
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @autonomous-agents
## Overview
Self-executing agents for the platform's continuous market operations and autonomous debugging.

## Instructions
- Goal-based agents: "Maximize ROI for Campaign X," "Debug Error Y."
- Implement Plan-Execute-Verify loops (PEV) for stable autonomicity.
- Use vector memories for agent long-term context retention.
- Secure fallback: Define manual override for autonomous execution.

## Examples
```python
# Autonomous PEV loop
async def autonomous_run(goal):
    plan = await planner.generate_plan(goal)
    for step in plan:
        result = await executor.run(step)
        if not await verifier.verify(result):
            # Self-correcting retry
            break
```
