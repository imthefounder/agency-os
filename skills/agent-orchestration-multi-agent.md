---
name: agent-orchestration-multi-agent
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @agent-orchestration-multi-agent
## Overview
Orchestrate multiple specialized agents for complex, parallel tasks in the the platform ecosystem.

## Instructions
- Define clear roles and responsibilities for each agent (Bidding, Valuation, Fraud, Risk).
- Implement state synchronization across parallel execution paths.
- Use lock-free data structures or atomic operations for shared state in high-concurrency loops.
- Monitor agent consensus for decision-making (e.g., bidding thresholds).

## Examples
```python
# Multi-agent bidding orchestration
class BiddingOrchestrator:
    def __init__(self, agents):
        self.agents = agents
        self.risk_gatekeeper = RiskAgent()

    async def execute_bid_cycle(self, content_id):
        # Gather parallel recommendations
        bids = await asyncio.gather(*[a.get_bid(content_id) for a in self.agents])
        # Validate through risk filter
        validated_bid = self.risk_gatekeeper.validate(max(bids))
        return validated_bid
```
