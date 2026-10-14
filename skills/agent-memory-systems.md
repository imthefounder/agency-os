---
name: agent-memory-systems
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# SKILL: Agent Memory Systems (Persistent Intelligence)

## Overview
Transforms the AI agent from a stateless entity into an intelligent, context-aware partner by implementing structured retrieval and storage of project DNA, creator history, and campaign state.

## Core Pillars
1. **Short-Term Context**: Management of the immediate prompt history.
2. **Episodic Memory**: Retrieval of past task successes and failures from `progress.txt`.
3. **Long-Term Memory**: Indexed project documentation and entity relationships (Creators, Campaigns, Assets).

## Integration in the platform
- **the assistant Integration**: Every interaction with a creator advertising marketplace engine must verify state against the latest `progress.txt` and relevant `docs/*.md`.
- **Knowledge Persistence**: When a complex reasoning chain occurs (e.g., ad pricing optimization), the logic should be summarized and appended to the relevant technical documentation in `docs/architecture/`.

## When to Use
- When resuming a complex task after a context reset.
- When generating content valuations that require historical context.
- When architecting new features that must remain compatible with legacy system design.

## Instructions
1. **Recall**: Search `progress.txt` and `tasks.json` before starting any implementation.
2. **Context Check**: Verify if the current task involves entities (Creators/Brands) with existing data in `data/` or `mocks/`.
3. **Update**: Upon completion, document the "Learnings" section in the task summary to feed the episodic memory loop.
