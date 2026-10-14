---
name: ai-agents-architect
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @ai-agents-architect
## Overview
Design and deploy specialized AI agents as modular services in the the platform ecosystem.

## Instructions
- Modularize agents by domain: Bidding, Risk, Valuation, Discovery.
- Define standardized agent communication protocols (OpenAI Function Calling/MCP).
- Monitor agent-to-agent negotiation for decision stability.
- Scalability: Deploy agents as lightweight, stateless micro-containers (Docker).

## Examples
```python
# Agent Registry Service
class AgentRegistry:
    def get_agent(self, domain='bidding'):
        # Return specialized Agent instance
        pass
```
