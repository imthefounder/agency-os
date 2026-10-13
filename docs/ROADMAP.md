# Roadmap

## Shipped in 1.0.0

Zero-dependency kernel, 28 agents, 12 playbooks, profile memory with sourced
facts and corrections, sandboxed tools, orchestrator with critic review,
queue, recurring jobs, local dashboard, offline demo mode, offline test suite.

## Next, in rough priority order

1. **Real retrieval when memory grows.** Keyword ranking is honest and cheap; a
   local BM25 index over facts and transcripts is the natural upgrade, still
   dependency-free.
2. **Model routing per tier.** Use a cheap model for triage and a strong one for
   memos, per agent, with a cost ceiling per run.
3. **Email and calendar ingest.** IMAP (stdlib) for inbox triage against real
   mail, with an explicit allowlist of folders and a dry-run mode first.
4. **Document formats.** Word, Excel and PDF output for deliverables that leave
   the building, generated only from the markdown rather than hand-built.
5. **Multi-user workplaces.** Profiles as separate mountable folders so a small
   team can share agents while keeping private context separate.
6. **Evals.** A scored golden set per agent (memo quality, brief accuracy) run in
   CI, so prompt edits are measured rather than vibed.
7. **The reviewer's memory.** Track which critic objections recur and promote the
   repeat offenders into `profile/rules.md` automatically.

## Explicitly not planned

- A cloud service. This is a local tool.
- A vector database. If retrieval must grow, it grows in a way a person can read.
- Autonomous outbound sending. Drafts are drafts.
