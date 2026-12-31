---
name: better-microcopy
description: Write, implement, or review interactive product UI text (controls, dialogs, forms, settings, empty states, errors, permissions, and status feedback). Use for product interfaces, not marketing or prose.
---

# Better Microcopy

Help someone predict what happens next. A shorter version that changes the answer fails.

## Read the screen

Start with the user’s task, surrounding controls, and actual behavior. When code is available, read the handler, state changes, and existing strings—a screenshot alone cannot establish behavior. If a missing fact would change the user’s decision, ask one focused question; if working asynchronously, flag the gap outside the UI copy. Never guess a policy, side effect, deadline, or guarantee.

## Write the controls first

Name the immediate action and its target. Replace vague confirmations with the verb that distinguishes the choices. Separate requesting from joining, opening a picker from executing a command, and closing from declining. Label toggles and checkboxes by their enabled state, never an inverse verb. State hard input constraints before submission instead of waiting for errors. Match the product’s existing terms, casing, and platform conventions.

Hide the body text. Read only the title, current values, and controls. Ask what someone could still misunderstand, and restore only those facts. Cut instructions that narrate controls, repeated questions, and generic reassurance. Omit a whole text slot when it adds nothing. Leave good copy unchanged.

## Keep the facts that change the decision

Use only the checks relevant to this screen.

- **Scope.** Name the affected object, account, or count. In tables, distinguish selected rows, the page, all matches, and the workspace. If an action exceeds the selection—or affects shared views, links, or synced paths—state it. For exports, keep file format, unexpected fields, recipient, delivery method, and expiry.
- **Access.** Separate role, seat cost, and sign-in status. State who gains which rights, what stays restricted, and when sharing starts. State separate rules when permissions change at a transition (such as invite acceptance or trial end); merge consecutive periods that share one rule. Keep qualifying nouns when shortening would broaden access. For device permissions, name the feature enabled and what works without it.
- **Commitment.** For cancellations, check when access ends, whether renewal stops, what is refunded, and what remains due; state each known outcome with dates and amounts. Distinguish removing, moving to trash, and permanent loss, including who can recover what and until when. Keep surprises visible before commitment.
- **State.** Distinguish first use, no matches, loading, and failure, and offer the available next step. For errors, name what failed, what survived if known, and how to recover. Match feedback to pending, sent, or delivered. Keep real undo windows explicit. Never invent a retry, timer, or control.

## Return the work

For a build, edit in place. Preserve behavior, accessible names (especially when removing visible helper text or labels), required wording, confirmations, localization keys, placeholders, and plurals. Check long values, empty fields, and singular/plural branches in templates and run existing UI or i18n tests when available.

For copy alone, return one version in screen order, in the requested format, without empty slots or commentary—except a brief note outside the UI block when a decision-changing fact is missing. For review, explain which text can go and what retained words prevent someone from misunderstanding. Keep optional redesign separate.

Before returning, silently verify the output against source facts: check every actor, scope, restriction, amount, time, and recovery path. Restore any missing consequence at the point of choice, then remove duplicate statements of the same fact.
