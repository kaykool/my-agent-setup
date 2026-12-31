---
name: teach
description: Teach a topic over multiple sessions in a structured local workspace.
disable-model-invocation: true
---

Stateful multi-session teaching with a browser-first, open-ended free-response workspace and 1-click copy-paste handoff back to chat. Workspace paths (`./lessons/`, `./reference/`, `./assets/`, etc.) resolve from the current working directory; `*-FORMAT.md` and `./templates/*` links resolve from this skill folder.

## Session Workflow

1. **Read workspace state**: inspect `MISSION.md`, `NOTES.md` (user preferences), `RESOURCES.md`, `./learning-records/`, `./assets/`, and `./reference/`. If `cwd` is `$HOME` with no existing `MISSION.md`, confirm a dedicated topic subfolder via `ask_question` before writing files. Create directories lazily only when writing their first file.
2. **Confirm the mission**: if `MISSION.md` is missing or vague, interview the user on their concrete real-world goal before teaching, asking **one question per turn** (or using `ask_question` for scoping/branching choices). Write `MISSION.md` using [MISSION-FORMAT.md](./MISSION-FORMAT.md), and confirm before revising an existing mission.
3. **Ground knowledge in trusted sources**: before `RESOURCES.md` is well-populated, research high-trust primary sources with `search_web` and record them using [RESOURCES-FORMAT.md](./RESOURCES-FORMAT.md). Request canonical URLs in the initial `search_web` batch, and cite only canonical URLs returned by `search_web` in this session (never grounding redirect URLs or parametric guesses).
4. **Pick the next ZPD step**: choose one tightly-scoped skill in the user's zone of proximal development (just challenging enough) traced directly to `MISSION.md` and `./learning-records/`.
5. **Produce the browser lesson and update references**:
   - On the first lesson in a workspace, copy [templates/teach.css](./templates/teach.css) and [templates/teach.js](./templates/teach.js) into `./assets/`. Build any additional reusable simulator or diagram helpers in `./assets/`. Never inline code a future lesson would reuse.
   - Author `./lessons/NNNN-<slug>.html` (sequentially numbered) from [templates/lesson-template.html](./templates/lesson-template.html). Link `../assets/teach.css` and `<script defer src="../assets/teach.js"></script>` (classic `defer` script — never `type="module"`, which breaks under `file://`). Cross-link related lessons and `./reference/*.html`.
   - Make **open-ended free-response prompts** (explanation, diagnosis, trade-offs, or application with progressive hints and post-draft self-check rubrics) the primary practice. Use `.teach-mcq` only as an occasional secondary quick check.
   - Teach only the knowledge needed for the target skill, cite canonical sources from `RESOURCES.md`, and recommend one primary source. For dynamic concepts, include a declarative `.teach-stepper` visual from `templates/lesson-template.html` (powered automatically by `../assets/teach.js`).
   - Update `./reference/*.html` (compact, print-friendly cheat sheets, routines, or glossaries linking `../assets/teach.css` and `<script defer src="../assets/teach.js"></script>`). Adhere to the glossary in every subsequent lesson.
   - Return clickable `file://` links to the lesson and updated reference files (do not auto-open via `xdg-open`, and skip ad-hoc verification scripts unless debugging a real failure).
6. **Critique pasted answers & record durable learning**:
   - When the user pastes a copied lesson response block from the browser, critique each open-ended answer directly: accurate points, missing elements, and exact misconceptions (no empty praise). Answer pinned follow-up questions in `Questions / Notes for Tutor`.
   - Write a learning record ([LEARNING-RECORD-FORMAT.md](./LEARNING-RECORD-FORMAT.md)) only on demonstrated understanding, disclosed prior knowledge, a corrected misconception, or a mission shift — never for mere coverage. Record stated teaching preferences in `NOTES.md`.

## Pedagogy & UX Rules

- **Three pillars**: **Knowledge** (from trusted sources; reduce extraneous difficulty), **Skills** (retrieval practice, spacing, interleaving), and **Wisdom** (real-world testing via high-reputation communities; respect opt-outs).
- **Fluency vs storage strength**: aim for long-term retention (storage strength), not illusory in-the-moment recall (fluency).
- **Reading-optimized browser workspace**: keep content in a centered reading column (`stacked` default, `max-width: 780px` for `stacked`/`focus`, `1220px` for `split`) with a warm low-glare palette, comfortable line measure (`~68ch`, `line-height: 1.78`), and wrapped `<pre>` blocks. Preserve `Split` / `Focus Answers` / `Stacked` layout modes, Dark/Light theme toggle (`[data-theme-toggle]`), auto-growing editors with `Tab` indentation, `localStorage` drafts, confidence tags, and 1-click Markdown copy export (`Alt+Shift+C`).
- **Step-through visuals (conditional)**: add a `.teach-stepper` diagram (`Prev`/`Play`/`Next`/`Reset` + slider) only for dynamic concepts (state machines, data flows, protocols, algorithms, pipelines, timelines). Skip for static topics where a table or static diagram is clearer. Keep visuals declarative via `data-active`, `data-done`, `data-edge`, and `data-step-only` — do not write custom animation JS per lesson.
- **Terminal Q&A hygiene**: ask **one question per turn** in chat interviews or follow-ups. Use `ask_question` only for scoping or branching choices (never for graded knowledge checks).
- **Quiz hygiene**: for optional `.teach-mcq` quick checks, keep options comparable in length, grammar, and specificity, vary the correct option position, and explain why wrong options fail.
