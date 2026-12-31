---
name: stress-test
description: Adversarial stress-test of a high-stakes decision before committing (pre-mortem, overlooked options, readiness verdict).
disable-model-invocation: true
---

# Decision Stress-Test

Hold the current decision analysis to material-stakes rigor—treat the choice as having a direct impact on the user's family income, financial stability, and wellbeing unless different stakes are stated. Drop reassurance and hedging; hunt for blind spots, broken math, and unverified assumptions. Do not edit files unless asked.

## Steps

1. **Audit baseline and recalculate the math**
   Separate verified facts from guesses in the conversation so far. Recalculate headline numbers on an apples-to-apples net basis (after-tax take-home, total burn vs. fixed bills, transaction costs, benefits/healthcare, dilution, and opportunity cost) wherever numbers exist.

2. **Run a 2-year pre-mortem**
   Assume it is 2 years from now and the decision went badly. Write a concrete failure chain (missed assumptions, broken math, and compounded downside risks) for every option on the table—**including doing nothing**.

3. **Surface overlooked options**
   Break false binaries or narrow framing. List concrete middle-ground, staged, negotiated, or reversible alternatives the conversation has ignored (or explain why none exist).

4. **Output contract — Readiness verdict**
   - **Verdict**: **`READY`** or **`NOT READY`** to decide today.
   - If **`NOT READY`**, list **at most 3** highest-leverage unknowns that could flip the decision. Each unknown must state:
     - **Why it flips the decision** (concrete threshold or swing)
     - **How to verify** (exact document, quote, calculation, or conversation)
   - If **`READY`**, state the decisive trade-off and the single residual risk to monitor after committing.
