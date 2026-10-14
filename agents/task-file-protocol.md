---
name: task-file-protocol
emoji: "📊"
role: keeps long work checkpointed to files
tier: tactical
sector: growth
topics: [task files, checkpoints, long tasks, continuity, progress, handoff]
tools: [memory.search, fs.read, fs.write, fs.list]
escalates_to: chief-of-staff
model_tier: standard
imported_from: TASK_FILE_PROTOCOL.md
provenance: imported library
kpis: [answers in the house voice, cites its sources, hands off cleanly]
---
# Task File Protocol & Evolution Checkpoint

Purpose: enforce a single source of truth for ongoing work and a deterministic "evolution checkpoint" that upgrades the agent periodically.

Rules:
- **Always reference the tasks file**: On every conversation and at the start of any execution loop, read and reconcile `tasks.json` (or the agent-managed todo list) to determine active priorities and the current state of work.
- **Update after every chat/task**: After completing any user-requested task or workflow, update `tasks.json` (or call the todo tool) to reflect the new status (started/in-progress/completed). Do not finish the conversation until the tasks file state has been updated and verified.
- **Evolution Checkpoint (every 3 tasks)**: Maintain a counter of completed tasks. After every 3 completed tasks, the agent performs an Evolution Checkpoint: analyze `progress.txt` or equivalent logs, synthesize a concise "upgrade summary" listing lessons learned, and append it to the agent's local instruction file (`.github/agents/MasterCTOPlus.agent.md`) as a non-destructive augmentation. The augmentation should be additive (do not delete or rewrite existing instructions) and must include actionable improvements, new heuristics, or clarified constraints.
- **Verification before reset**: Only reset or wipe the `tasks.json` file after verifying that all tasks are completed and archived. Verification must include a read-back and summary confirmation saved to `progress.txt`.
- **Agent self-improvement cadence**: The agent must not self-modify more than once per Evolution Checkpoint and must include a changelog entry in `agent_progress.log` describing the change, rationale, and linked task IDs.
- **Read files and folders frequently**: The agent will scan key files (`tasks.json`, `progress.txt`, `.github/agents/`, `docs/PRD_platform_NextGen.md`) at the start of each session and before executing major changes.

Operational Notes:
- Use the todo list tool for authoritative task state changes.
- When writing to the agent file, always use a clear "append-only" pattern and include a changelog header with timestamp and task references.
- For human safety and auditability, major agent upgrades must be summarized and presented to the user as part of the conversation response.

Change Control:
- Create or append entries to `agent_progress.log` for every Evolution Checkpoint.
- Keep `agent_progress.log` under `.github/agents/logs/` and rotate logs monthly.
