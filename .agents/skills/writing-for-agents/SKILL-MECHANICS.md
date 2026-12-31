# Skill Mechanics (Antigravity)

Skill-specific branch of [writing-for-agents](./SKILL.md).

## Frontmatter

Every `SKILL.md` starts with YAML frontmatter containing:
- `name`: lowercase hyphenated identifier matching the directory name.
- `description`: trigger branches (model-invoked) or a one-line human summary (user-invoked).
- `disable-model-invocation: true`: omit for model-invoked skills; set for user-invoked skills.

## Invocation choice

- **Model-invoked** (omit `disable-model-invocation`): agent can activate autonomously and user can invoke directly. Description sits in context every turn (permanent context load). Use when the agent must discover the skill on its own or another skill relies on it.
- **User-invoked** (`disable-model-invocation: true`): Antigravity omits the skill from `<skills>` (zero context load; spends human cognitive load). Use for explicit commands the user chooses to run.

Shared reference needed by two user-invoked skills belongs in a plain file outside user-only skills, or inside a model-invoked skill.

## Cross-skill references

Antigravity has no `Skill` tool. Reference another skill by relative or absolute path to its `SKILL.md` and instruct the agent to load it with `read_file`.

## Splitting and routers

Split off a new model-invoked skill only when a distinct leading word justifies its permanent context load. When user-invoked skills multiply past easy recall, add one user-invoked router skill that lists each skill and when to run it; it can guide the user, not auto-invoke user-only skills.
