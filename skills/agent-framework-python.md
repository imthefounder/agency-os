---
name: agent-framework-python
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @agent-framework-python
## Overview
Comprehensive Python frameworks (LangChain, AutoGPT, CrewAI) for the platform agent integration.

## Instructions
- Standardize tool usage (e.g., JSON schemas for bidding API).
- Implement robust retry/error logic for LLM-based agent actions.
- Use async IO for high-performance agent processing.
- Monitor agent state across long-running autonomous workflows.

## Examples
```python
# LangChain integration for Agent Tools
from langchain.tools import Tool
bid_tool = Tool(
    name="the platform Bidding API",
    func=platform_bidding_func,
    description="Place bids on content assets"
)
```
