---
name: systematic-debugging
description: Debug failing tests, runtime errors, flaky behavior, and regressions. Use whenever investigating a bug before editing code.
---

# Systematic Debugging

Prove the root cause before changing production code.

## Workflow

1. **Capture the exact failure**
   Record the exact command, exit code, full error/traceback, inputs, and environment. Never paraphrase an unseen error.

2. **Establish a _red_ repro**
   Create or isolate the smallest deterministic command or test that reproduces the failure. For flakes, quantify the failure rate and isolate the nondeterminism source (ordering, time, shared state, concurrency, env). Keep production code untouched until the repro goes _red_ (temporary diagnostic instrumentation is allowed).

3. **Prove the root cause**
   Trace backward from the symptom to the origin. State 1–2 falsifiable hypotheses and test them with targeted reads, diagnostic logs, or `git bisect`. Stop investigating only when the causal mechanism explains every observed symptom.

4. **Fix at the cause and check siblings**
   Apply the minimal fix at the root cause. Grep the codebase for sibling occurrences of the same broken pattern and address or report them.

5. **Prove _green_ and guard**
   Re-run the exact repro command (must pass). Add or update a targeted regression test when a test suite exists. Run affected tests and remove all temporary debug instrumentation.

6. **Anti-thrash stop-gate**
   After 2 failed fix attempts, stop editing. Re-read the raw failure output, challenge your core assumption, and report verified facts plus remaining hypotheses if blocked.
