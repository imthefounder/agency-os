---
name: chat-intelligence
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# SKILL: Chat Memory & Intelligence System

## OVERVIEW
The Chat Memory & Intelligence System is an elite synchronization framework designed to persist conversations, analyze project evolution, and provide a queryable knowledge base for the OMNICTO. It ensures that no insight is lost and every technical decision is traceable.

## CORE CAPABILITIES
1. **Memory Persistence**: Compact, markdown-based storage of all chat sessions in `.logs/chats/`.
2. **Mistake Diagnosis**: Analyzes previous session failures to prevent regression.
3. **UI/UX Versioning**: Tracks UI changes discussed in chat for easy "recall and revert" operations.
4. **Contextual Retrieval**: Sourced from both chat logs and `progress.txt` to provide a unified history.
5. **Memory Optimization**: Uses markdown for maximum readability-to-size ratio.

## USAGE PROTOCOL
### 1. Persistent Logging
At the start of every session (or after a major task completion), the Memory Agent summarizes the current state and appends it to `.logs/chats/SESSION_{YYYYMMDD}.md`.

### 2. Diagnosis & Reversion
If a mistake is identified, use the `recall_chat_context` command to search for the specific conversation where the decision was made.

### 3. Efficiency Standards
- Use **Markdown** (.md) for storage (30-50% more storage-efficient than nested JSON for text-heavy logs).
- Use **Task Sharding** to keep `tasks.json` lean while keeping full history in `.logs/chats/`.

## DIRECTORY STRUCTURE
- `.logs/chats/`: Raw chat logs organized by date and topic.
- `.github/agents/memory-agent/`: Intelligence definitions for memory processing.
- `docs/handover/`: High-level strategic context transfers.

## AUTOMATION HOOKS
- **Pre-Flight Check**: Read the last 3 chat logs to restore cognitive state.
- **Post-Flight Sync**: Generate "Context Handover Summary" into the today's log.
