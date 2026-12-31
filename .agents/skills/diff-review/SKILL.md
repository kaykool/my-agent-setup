---
name: diff-review
description: Adversarial pre-ship audit of local git changes or a branch diff.
disable-model-invocation: true
---

# Diff Review

Audit the diff like a skeptical reviewer hunting bugs before ship. Do not edit files unless asked.

## Steps

1. **Gather diff and surrounding context**
   Run `git status -sb` and `git diff` (staged + unstaged), or `git diff <base>...HEAD` when reviewing a branch or commit range. Read surrounding code for every non-trivial hunk so you evaluate real runtime behavior, callers, and contracts—not isolated lines.

2. **Run relevant adversarial passes**
   Apply only the categories that touch the diff:
   - **Correctness & edge cases**: boundary, empty, or null inputs; invalid state transitions; partial failure; race conditions; broken callers or public contracts.
   - **Security & secrets**: injection, auth or permission flaws, path traversal, leaked secrets or tokens, unsafe subprocess calls or deserialization.
   - **Reliability & performance**: swallowed errors, missing timeouts, unclosed resources, non-atomic writes, unbounded loops or memory, N+1 queries, unsafe migrations.
   - **Tests & hygiene**: missing coverage for new branches or bug fixes, tests that mock away the failure mode, leftover debug code or unintended file changes.

3. **Filter ruthlessly**
   Keep only defects that break correctness, security, data integrity, or reliability. Drop style nits, formatting preferences, and hypothetical complaints without a concrete failure path.

4. **Output contract**
   - **Findings** ranked `Critical` → `High` → `Medium` (or if zero defects remain, state checked scope and any residual untested risk in 2–4 lines). For each finding include:
     - Clickable `file://` path and line range
     - Concrete failure scenario (input/condition → wrong behavior)
     - Minimal fix
   - **Verdict** (last): `READY`, `FIX BEFORE SHIP`, or `BLOCKED`.
