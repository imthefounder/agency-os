# Security and privacy

## The threat model, honestly stated

This runs on your machine, on your files, with your API keys. The risks that
matter are: an agent writing somewhere it should not, an agent running a command
it should not, a key leaking into a log or a prompt, and private material
appearing in an external document.

## Controls

| Risk | Control |
|---|---|
| Path escape | Every path resolves under the workspace root; escapes raise `ToolError`. Tested with `../`, absolute paths and nested traversal. |
| Shell | Off unless `allow_shell` is set. Even then, only agents with `shell.run` in their allowlist can call it, and commands run without a shell metacharacter path. |
| Network | Off unless `allow_network` is set. `http.get` refuses when disabled. |
| Deletion | No tool deletes. Writes land in `outbox/` or the run folder. |
| Key leakage | Keys are read from env/`.env`, sent only to the configured provider, never printed. `config` reports presence and length only. |
| Dashboard exposure | Binds `127.0.0.1`. No auth by design, because it is not reachable off-box; do not put it behind a public proxy. |
| Runaway spend | `max_agent_calls`, `max_tokens_per_run` and `max_revisions` per run; the loop fails closed on breach. |
| Prompt injection through content | Retrieved content is treated as data. Hard rules in `profile/rules.md` are injected into every call, and the critic is instructed to flag instruction-shaped content in artifacts. |
| Confidentiality between contexts | Rule 5: one founder's numbers never appear in another founder's document. |

## Data at rest

Everything is in the repository folder: `profile/`, `journal/`, `memory/`,
`outbox/`, `inbox/`. Nothing is transmitted anywhere except the model call you
configure. Delete the folder and the workplace is gone; back it up and the whole
institution moves.

## What is deliberately not included

- No telemetry, no analytics, no phone-home on startup.
- No scraping behind a login, and no automation of a platform against its terms.
- No credential storage: `.env` is gitignored, and the tests assert that no key
  value appears in any command output.

## If you enable shell

`allow_shell: true` is a real capability. Prefer `autonomy: propose` so the
automation agent writes a script and shows it to you instead of running it. The
`crisis-response` and `safety` rules in `profile/rules.md` apply.

## Reporting

This is a personal-scale tool. If you find a sandbox escape, open an issue with
the exact path or command that escaped — the test suite has a place for it.
