---
name: subagent-driven-development
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# SKILL: Subagent-Driven Development (the platform Standard)

## Overview
A workflow pattern where a "Controller" agent dispatches context-isolated "Subagents" for specific tasks to prevent context pollution and maximize quality through mandatory reviews.

## The Subagent Protocol
1. **Controller**: The primary agent (Copilot) defines the **Task Specification** (what to build) and the **Quality Standard** (acceptance criteria).
2. **Subagent**: A fresh agent instance (`runSubagent`) executes the technical work within a focused scope.
3. **Review**: The Controller validates the Subagent's output against the Spce before merging or proceeding.

## Implementation in the platform
- **Refactoring**: Use for massive file edits (e.g., updating all marketplace components).
- **Backend Services**: Use for specialized logic like real-time bidding algorithms.
- **Testing**: Dispatch subagents to write unit tests for newly implemented features.

## When to Use
- Large-scale refactors where the primary context is too small.
- Deep specialized research tasks (e.g., scraping competitor pricing model).
- Generating large boilerplate sections or migrating state management.

## Workflow Instructions
1. **Spec Phase**: Write a detailed prompt in a temporary file or documented plan (`docs/plans/`).
2. **Dispatch**: Use `runSubagent` with the spec and a clear description.
3. **Verification**: Once the subagent returns, run `npx tsc` and the project tests to verify the integration.
