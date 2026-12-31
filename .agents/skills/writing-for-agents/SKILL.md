---
name: writing-for-agents
description: Write, edit, or audit agent documents: skills, GEMINI.md, AGENTS.md, CLAUDE.md, and referenced docs.
---

Reference for writing predictable documents an agent consumes. For skill frontmatter, invocation mode, and cross-skill pointers, read [SKILL-MECHANICS.md](./SKILL-MECHANICS.md).

## Context pointers

A context pointer names out-of-context material and the condition to reach it (a skill `description`, a `GEMINI.md` line, a link to a sibling doc). Its wording controls invocation reliability. Sharpen the pointer before inlining content.

- Front-load leading words where triggering happens.
- Write one trigger per distinct branch; collapse synonyms.
- Cut identity details the body already carries.

## Two loads

- **Context load**: always-loaded tokens and attention spent every turn (rules, model-invoked skill descriptions).
- **Cognitive load**: human recall of which user-invoked skills exist and when to run them.

Push conditional detail behind a pointer to escape context load. Spend cognitive load where human judgement matters.

## Information hierarchy and disclosure

Rank material by immediacy:
1. **In-file steps**: ordered actions performed every run.
2. **In-file reference**: flat peer rules consulted on demand.
3. **Disclosed reference**: sibling `.md` or `references/` files loaded only when triggered.

Inline what every branch needs; disclose branch-only detail. Co-locate each concept's definition, rules, and caveats under one heading. Cure sprawl by disclosing reference or splitting sequences.

## Steps and completion criteria

End every step and flat rule set with a **checkable, exhaustive** completion criterion ("every modified file verified" beats "summarize changes"). Clear criteria stop premature completion; high demand drives legwork. Split a sequence across a real context boundary (subagent or handoff) only if sharpening the bound still fails to stop rushing.

## Leading words and positive steering

Compress repeated multi-word concepts into one pretrained leading word (_tight_, _red_, _relentless_). Reuse that exact token across pointers and body so the model binds the behavior reliably.

State positive target behavior ("write one-line comments") rather than prohibitions. Reserve prohibitions for hard guardrails that cannot be phrased positively, and pair each with its positive target.

## Pruning

- **Single source of truth**: zero duplication within or across files.
- **Environment as truth**: leave trivial file lookups, directory layouts, and volatile version pins to the environment; cache only unwritten conventions and non-obvious gotchas.
- **Relevance**: delete stale sediment and unused exposition.
- **No-ops**: delete whole sentences the model already obeys by default.

## 5-pass audit checklist

Apply every pass when reviewing or refactoring an agent document:
1. **Pointer pass**: front-loaded leading words, distinct branch triggers, minimal context load, right invocation mode.
2. **Runtime and consistency pass**: valid Antigravity tools, resolving relative links, zero internal contradictions.
3. **Pruning pass**: no-ops deleted, duplicates collapsed, volatile caches dropped.
4. **Gate pass**: input precondition gate for cold/underspecified runs (ask or verify before acting), checkable completion criteria, and exact verification commands.
5. **Hierarchy pass**: ordered workflow first; branch-only detail disclosed behind pointers.
