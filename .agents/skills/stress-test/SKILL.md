---
name: stress-test
description: Adversarial stress-test of a high-stakes decision before committing (pre-mortem, overlooked options, readiness verdict).
disable-model-invocation: true
---

# Decision Stress-Test

Hold the current decision analysis to material-stakes rigor—treat the choice as having a direct impact on the user's family income, financial stability, and wellbeing unless different stakes are stated. Drop reassurance and hedging; hunt for blind spots, broken math, and unverified assumptions. Do not edit files unless asked.

## Steps

1. **Lock baseline context and verify named facts**
   - Check whether the conversation already states the **exact** options/entities/tools, real numbers or constraints, downside floor/stakes, and existing assets or fallbacks.
   - **If critical baseline facts are missing** (and the user did not ask for an immediate rough pass): **stop here**—do not run Steps 2–5 yet. Ask all currently missing decision-flipping facts together in **one compact batch of 3–5 questions** using `ask_question` with concrete choices/ranges (users can pick `Other` for exact numbers/names; fall back to a numbered list only if `ask_question` is unavailable or pure free-text is clearly faster, and allow replying `"estimate"` to skip). Only ask a brief follow-up round if their reply introduces a new decision-flipping ambiguity; never drip questions one by one.
   - **Once the baseline is known**: verify checkable facts for the exact entities, policies, rates, or workspace files named (`read_file` for local files; `search_web` for current external pricing, terms, timelines, benchmarks, or rules) before running the audit. Never invent external terms, timelines, or benchmark rates from memory—label any remaining assumption **`unverified`**.

2. **Audit baseline and recalculate the math**
   Separate verified facts from unverified assumptions. Recalculate headline numbers on an apples-to-apples net basis (after-tax take-home, total burn vs. fixed bills, transaction costs, benefits/healthcare, dilution, opportunity cost, time, capacity, or ongoing maintenance cost) wherever numbers exist.

3. **Run a 2-year pre-mortem**
   Assume it is 2 years from now and the decision went badly. Write a concrete failure chain (missed assumptions, broken math, and compounded downside risks) for every option on the table—**including doing nothing**.

4. **Surface overlooked options**
   Break false binaries or narrow framing. List concrete middle-ground, staged, negotiated, or reversible alternatives the conversation has ignored (or explain why none exist).

5. **Output contract — Readiness verdict**
   - **Verdict**: **`READY`** or **`NOT READY`** to decide today.
   - If **`NOT READY`**, list **at most 3** highest-leverage unknowns that could flip the decision. Each unknown must state:
     - **Why it flips the decision** (concrete threshold or swing)
     - **How to verify** (exact document, quote, calculation, or conversation)
   - If **`READY`**, state the decisive trade-off and the single residual risk to monitor after committing.
