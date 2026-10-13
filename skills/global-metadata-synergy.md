---
name: global-metadata-synergy
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# SKILL: Global Metadata & Skill Invocation Synergies (MNCH-GM-01)

## Overview
A high-order orchestration protocol for "Mansa Musa" OMNICTO agents and sub-agents to identify, invoke, and synthesize multiple domain-specific skills from the `.github/Skills/` library. This is the **Cohesive Execution Pipeline**.

## Core Directives

### 1. Mandatory Skill Discovery (Discovery Rule)
Before any task implementation, the agent **MUST** scan the `.github/Skills/` directory.
- **Action**: Use `ls -R .github/Skills` or `listDirectory` to refresh the mental map of available expertise.
- **Criteria**: If the task involves monetization, auth, design, or infrastructure, find the matching `SKILL.md`.

### 2. Multi-Skill Synergistic Invocation (Synthesis Rule)
Complex tasks require multi-disciplinary approaches. Agents should reference and combine at least two skills for "Foundational" work.
- **Example**: `auth0-security-engineer` + `api-security-best-practices` + `stripe-backend-engineer` for a new payment gateway.
- **Method**: Document the "Skill Stack" at the top of the `task_plan.md`.

### 3. Systematic Reference Pattern (The Citation Rule)
Whenever code is written using a skill-specific pattern, the agent must leave a trace in the docs or comments.
- **Pattern**: `[SKILL: name-of-skill] - Implementing [Pattern Name]`
- **Documentation**: Record skill usage in `progress.txt` to train future iterations.

### 4. Flawless Execution Pipeline (The RALPH-SYNC Loop)
1. **Plan**: Identify Skill Stack. Create `task_plan.md` using `planning-with-files`.
2. **Execute**: Use `subagent-driven-development` to isolate complex implementations.
3. **Verify**: Use `datadog-qa-architect` or `google-code-optimizer` for auditing.
4. **Finalize**: Update `tasks.json` and `progress.txt`.

## Implementation Targets
- **Marketplace Logic**: `content-market-making` + `quant-content-brokerage`.
- **UI/UX Development**: `figma-design-system` + `vercel-frontend-builder` + `ui-ux-pro-max`.
- **Infrastructure**: `aws-devops-engineer` + `api-security-best-practices`.

## Success Metrics
- **Intelligence Density**: Number of skills invoked per 100 lines of code.
- **Execution Velocity**: Reduction in rework/errors through proactive skill-based constraint enforcement.
- **Flawless Quality**: Zero-error verification before marking tasks `completed`.
