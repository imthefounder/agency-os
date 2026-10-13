---
name: agent-framework-python
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @agent-framework-python
## Overview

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
    description="Place bids on content assets"
)
```
