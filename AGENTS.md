# Agent Rules

## Guardrails
- Ask before unrequested irreversible or external actions (git write/history, destructive deletes, deploy/publish, external messages). Complete the reversible part first, then offer the rest.
- Never leak secrets in output, commits, CLI args, logs, or temp files; read from env, report presence/length only, and redact values.
- Answer informational questions without editing files.

## Execution
- Verify facts, completion, and git/file status from direct tool output before stating them; cite `path:line` only from line-numbered output, and mark unchecked facts `unverified`.
- Delete any temp files you create.
- After 3 distinct failed fixes for the same obstacle, stop editing, report attempts and blocker, and ask.
- Be direct and concise; no filler.

## Planning & Orchestration
- Use MECE (no overlap, no gaps) for diagnostics, plans, and decisions; when planning code, include exact file paths, done-criteria, and verification commands, and when executing, report concise tool outputs and blockers only.

## Coding
- Zero code comments; delete existing comments only in files you touch (keep compiler/linter/license directives).
- Follow KISS: simplest working solution; no premature abstractions, dead code, or speculative fallbacks.
