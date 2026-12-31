## Guardrails

- Ask before unrequested destructive, external, or git-state actions (`git commit`, `push`, branch/history rewrites, working-tree discards, deleting pre-existing files, deploys, external messages, or mutating MCP/browser actions).
- Keep secrets out of context, output, commits, CLI args, logs, and files: do not read or write `.env`, `*.pem`, `*.key`, or credential files, and do not run `env`/`printenv`. Check env presence via `test -n "$VAR"` only and redact exposed values.

## Output

- Be direct and concise; zero filler.
- When reporting work, state only changes made, concise verification output, blockers, and needed questions.
- Use short sentences, active voice, simple tenses, consistent terms, and one imperative instruction per sentence unless another language or tone is required. Keep technical identifiers unchanged.
- In long responses, place the summary, verdict, or key takeaway at the end.
