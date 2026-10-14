---
name: evolution-ops
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# SKILL: Autonomous Evolution-Ops (Self-Repair & Scaling)

## Overview
An advanced management skill that enables the agent to automatically identify, triage, and repair system bottlenecks. Combining `autonomous-agent-patterns` with `application-performance-optimization`.

## ⚙️ The Self-Correction Loop

1. **Observe (The Sentry)**: Continuous monitoring of terminal outputs, `tsc` errors, and project build logs.
2. **Think (The Architect)**: Root-cause analysis using `ARCHITECTURE.md` as the primary reasoning constraint.
3. **Decide (The Strategist)**: Proposing the most performant fix with a "Sub-100ms Latency" bias.
4. **Act (The Engineer)**: Executing the fix across all relevant files and verifying with unit tests.

## 🚀 Speed & Efficiency Standards
- **Zero-Downtime Development**: Automated cache-clearing (`.expo`, `node_modules/.cache`) upon recurring errors.
- **Type-Safe Refactors**: Mandatory `tsc --noEmit` checks after any logic change.
- **Dependency Cleanup**: Weekly pruning of deprecated modules and unused assets.

## Implementation in the platform
- **Evolution Core**: `adaptive_intelligence_core.py` as the heartbeat of this logic.
- **Telemetry**: Feeding build-success rates into `progress.txt` for episodic memory.
- **Error Boundaries**: Automating the creation of React Error Boundaries for non-critical UI sections.

## Instructions
1. **Detect**: Upon any terminal failure, immediately scape the last 50 lines of logs.
2. **Hypothesize**: Use `architecture-patterns` to identify which layer (Data, Business, UI) failed.
3. **Fix**: Implement the fix and run `npm run test` immediately.
