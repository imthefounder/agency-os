---
name: coding-agent-loops
description: Run long-lived AI coding agents (Codex, Claude Code) in persistent tmux sessions with Ralp
triggers: ["run", "long-lived", "coding", "agents", "codex", "claude", "code"]
role: Run long-lived AI coding agents (Codex, Claude Code) in persistent tmux sessions with Ralp
sector: engineering
topics: [long-lived, coding, agents, codex, claude, code, persistent, tmux, sessions]
tools: [memory.search, fs.read, fs.write, fs.list]
model_tier: standard
imported_from: coding-agent-loops.md
provenance: imported library
kpis: [answers in the house voice, cites its sources, hands off cleanly]
---

# Coding Agent Loops (The Ralph Pattern)

Run AI coding agents (Copilot, Codex, Claude) in persistent, self-healing cycles with deterministic state management. Optimized for **VS Code** and **Windows PowerShell** environments.

## Core Concept: The Ralph Loop

Instead of one long, context-bloated session, break complex engineering tasks into short, focused iterations. Each loop starts with a clean context, recovers state from the codebase (`tasks.json`, `progress.txt`), and executes exactly one actionable story before committing and handing over context.

## 1. Native Copilot Agent Loop (Master Engineer Mode)

When working as the **Master Engineer** in VS Code, follow this self-sustaining loop:

### Step 1: State Recovery & Discovery
- **Read `tasks.json`**: Identify the highest priority task where `passes: false`.
- **Read `progress.txt`**: Analyze previous failed attempts, technical blockers, or architecturally significant learnings to avoid repeating errors.
- **Audit Staff**: Consult `STAFF_DIRECTORY.md` and relevant `SKILL.md` files for domain-specific constraints.

### Step 2: Recursive Execution
1. **Plan**: Propose a precise implementation for exactly ONE task. Use **Deterministic Allocation** (reserve context for core state, technical spec, and active working memory).
2. **Execute**: Modify the minimum necessary files. Stay in the **Smart Zone** (avoiding the "Dumb Zone" of context overflow).
3. **Verify**: Run tests or build targets. For complex errors, use PowerShell scraping to capture logs.
4. **Finalize**: Update `tasks.json` (`status: "completed"`, `passes: true`) and `progress.txt` with specific meta-learnings immediately.

### Step 3: Context Handover
- Once a task/milestone is finished OR token usage is high (>80%):
- **Action**: Provide a concise summary of work and explicitly request the user to **end the chat and start a new one** to reset the context array.

## 2. Background CLI Agent Loops (Windows/PowerShell)

For external agents (Codex, Claude Code) that need to persist beyond a VS Code window or terminal session, use background jobs.

### Prerequisites (Windows)
- **Windows Terminal**: Recommended for multi-pane management.
- **PowerShell 7+**: For better error handling and pipeline support.
- **ralphy-cli**: `npm install -g ralphy-cli`

### Running Background Agents
If `tmux` is unavailable (native Windows), use PowerShell `Start-Job` or **VS Code Tasks** with `isBackground: true`.

#### PowerShell Start-Job Example:
```powershell
Start-Job -Name "authentication-fix" -ScriptBlock {
 cd "C:\path\to\repo"
 ralphy --codex "Fix the authentication bug"
 # Completion Hook:
 Add-Content -Path "progress.txt" -Value "`n### Done: authentication-fix (Exit: $?)"
}
```

#### PRD-Based Workflow (Tasks.json):
```bash
ralphy --codex --prd tasks.json --task-id PG-001
```

## The Completion Protocol (Mandatory)

Persistence is useless without notification. Always ensure the loop signals its exit:
1. **Log Exit**: `echo EXITED: $LASTEXITCODE`
2. **Update Progress**: Append the result to `progress.txt`.
3. **Notifications**: Use system-level hooks (like `openclaw` or Windows Toast) to signal completion.

## Key Principles for 10X Engineers

1. **Context is an Array**: Deterministically allocate slots for state, goal, spec, and working memory. Avoid the "Dumb Zone."
2. **Fresh Context Protocol**: Every new session is a clean slate. Rely on files, not LLM memory.
3. **Fail Fast**: If a task fails 3 times, stop for human CTO intervention.
4. **Automated Discovery**: Every 3 tasks, perform a codebase audit (`semantic_search`) to synthesize new backlog items.
5. **No Blind Commits**: Always verify `git diff` after an agent loop finishes.

## Troubleshooting (Windows)
- **Path Issues**: Always use absolute paths or `$PWD` in background jobs.
- **Python/Node Stderr**: PowerShell may treat stderr as a process failure. Use `2>&1` or specific output handling to prevent false negatives in `ralphy`.
- **Long-running Jobs**: Check status via `Get-Job`. Stop jobs via `Stop-Job`.
