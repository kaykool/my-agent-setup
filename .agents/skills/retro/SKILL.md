---
name: retro
description: Conduct an evidence-backed retrospective on an Antigravity session to improve repo checks, skills, and rules.
disable-model-invocation: true
---

The user requested a **retrospective** to improve the coding environment for future runs.

## Steps

1. Read [writing-for-agents/SKILL.md](../writing-for-agents/SKILL.md) with `read_file` to align with the steering-document rules.
2. Inspect primary evidence for the specified session (default: the current conversation):
   - Transcript: `<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` (when `truncated_fields` is present, read only the corresponding line from `transcript_full.jsonl`).
   - Workspace steering and guardrail files: `GEMINI.md`, `AGENTS.md`, `.agents/skills/`, build/lint/typecheck/test scripts, pre-commit hooks, and CI workflows.
3. Diagnose failures, wasted tool loops, missing visibility, and steering bloat. Assign every finding to the **highest-leverage fix tier** (prefer deterministic, zero-context fixes first):
   - **Tier 1 — Automated guardrail**: lint, typecheck, test, pre-commit hook, or CI job. Inspect existing scripts and CI first so an unwired or broken check is fixed rather than reinvented; a repo with no automated check is itself a finding. Route every mechanical violation (syntax pattern, banned API, import shape, file location) here, never to prose rules.
   - **Tier 2 — Skill or tool fix**: missing workflow gate, broken tool reference, expensive or repetitive tool loop, or missing read-only information access (logs, status commands, diagnostics).
   - **Tier 3 — Steering rule / navigation pointer** (last resort — permanent context cost): concise pointer in `GEMINI.md` or `AGENTS.md` for genuine judgement calls or hidden dependencies, plus pruning no-ops and sediment from bloated steering files.
4. Present findings ranked by severity. Every finding must include:
   - **Evidence**: exact turn, tool call, error message, or file path + line range.
   - **Root cause**: why the failure or waste happened.
   - **Fix tier**: Tier 1, Tier 2, or Tier 3.
   - **Proposed change**: concrete, minimal edit or command.
   - End with a brief **Summary & top priority** block naming the 1–2 highest-leverage actions to approve first.

Wait for user approval before modifying files.
