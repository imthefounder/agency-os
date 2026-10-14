---
name: planning-with-files
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# SKILL: Planning with Files (Manus-Style)

## Overview
A systems-thinking approach to agent reasoning where findings are persisted directly into the workspace to serve as persistent memory. It uses the "2-Action Rule": save findings to disk after every two operations.

## Core Templates

### 1. `task_plan.md`
- **Objective**: High-level goal.
- **Phases**: Breakdown into Foundation, Core, and Optimization.
- **Success Criteria**: Measurable outcomes (e.g., `<100ms latency`).

### 2. `findings.md`
- **Observations**: Specific issues found during research.
- **Decisions**: Architecture choices with rationale.
- **Constraints**: Identified limitations of the existing codebase.

### 3. `progress.md`
- **History**: Chronological log of actions taken.
- **Error Log**: 3-Strike rule for failures.
- **Learnings**: Knowledge to persist for the next session.

## Integration in the platform
- **Continuous Intelligence**: All complex implementations (e.g., ad inventory market-making) MUST start by initializing these three files in `docs/plans/{feature_name}/`.
- **Session Recovery**: In a new chat, the agent's first action is to read the latest `progress.md`.

## When to Use
- Any multi-step task involving 3+ file edits.
- Debugging complex, non-obvious issues.
- Architecting system-wide changes.

## Protocol Instructions
1. **Initialize**: Create the three plan files at the start of any new epic.
2. **Snapshot**: Update `findings.md` every time a new pattern is discovered.
3. **Commit**: Finalize `progress.md` and `tasks.json` status before ending the session.
