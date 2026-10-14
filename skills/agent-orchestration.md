---
name: agent-orchestration
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# SKILL: Agent Orchestration (Multi-Agent Optimization)

## Overview
A framework for coordinating multiple specialized AI agents with sub-100ms latency targets to manage a creator advertising marketplace and self-evolution core.

## 🚀 The Multi-Agent Protocol

1. **Orchestrator (The Controller)**:
   - **Task Profiling**: Identifies if a task is better suited for a specialized sub-agent.
   - **Context Allocation**: Distributes relevant file segments and state data.
2. **Specialized Agents**:
   - **Bidding Agent**: Focuses on real-time marketplace algorithms (+100ms latency limit).
   - **Moderation Agent**: AI-driven safety and compliance analysis for content assets.
   - **Coding Agent**: Handles file refactoring and test-driven development.
   - **Data Analyst Agent**: Performs quantitative analysis in Python/SQL.
3. **Synthesis & Quality Control**:
   - **Review Phase**: Final verification of all sub-agent outputs against the "the platform Standard".
   - **Token Efficiency**: Intelligent caching of recurring reasoning patterns.

## Implementation in the platform
- **Self-Evolution**: Use `adaptive_intelligence_core.py` as the primary orchestrator for backend updates.
- **Async Execution**: Dispatch long-running tasks (e.g., massive log scraping) to background threads.
- **Isolated Memory**: Each agent maintains its own "episodic memory" via task-specific `findings.md`.

## When to Use
- Any complex operations involving both frontend and backend changes.
- Scaling automated marketplace operations that require multi-modal analysis (Vision + Price Logic).
- Researching and implementing new ad-execution algorithms.

## Workflow Instructions
1. **Profile**: Determine if a task can be parallelized.
2. **Execute**: Dispatch specialized sub-agents via `runSubagent`.
3. **Verify**: Merge results only after automated tests pass.
