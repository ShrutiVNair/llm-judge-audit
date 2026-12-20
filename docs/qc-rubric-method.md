# Per-task QC rubric audits

The LLM-judge gives one verdict per task. A rubric audit goes the other way: it checks one task against a fixed list of criteria, and every pass or fail has to point at a file and line. I used these audits on individual tasks to confirm or overturn what the judge said. The audits were run with an agent (`harbor check` with Claude) and then reviewed and decided by me.

The rubric belongs to my employer and is not reproduced here. This page describes how the audits were structured.

## Structure

- **Criteria in parts.** There is a common part that applies to every task, plus parts specific to the task type (re-implementation, optimisation, ML). In the example audit there were 35 criteria in total.
- **Severity tiers.**
  - **Critical:** a failure means the score cannot be trusted. Examples: the answer material is readable by the agent, the candidate code runs with privileges, or the network is not blocked during grading.
  - **Blocking:** must be fixed before delivery. Examples: the instruction gives away scoring internals, the docs disagree with the verifier, or the reward formula is unsound.
  - **Advisory:** a quality issue. Example: the instruction is wordy.
- **Overall verdict.** Any Critical or Blocking failure means the task fails its compulsory criteria.
- **Three independent votes per criterion.** The verdict is the majority, and the votes are recorded (for example `fail/pass/fail`) so a split decision is visible.
- **Evidence for every verdict.** Each verdict cites `file:line` and quotes the text where that matters. "Looks fine" is not evidence.

## Example (aggregate)

One audited task scored 30 pass, 4 fail and 1 not applicable out of 35 criteria. The 4 failures were 1 Critical, 2 Blocking and 1 Advisory. Each failure came with a concrete fix. For example: replace a log-only network probe with one that needs a real reply and treats a reply as a verifier fault; delete one sentence that disclosed the partial-credit scheme; add a missing metadata section.

## Kinds of criteria (generalised)

| Area | What is checked |
|---|---|
| Instruction | The goal is in the first sentence, every path it names exists, and it gives no scoring internals, grader internals or solution hints. |
| Docs | The docs read as project documentation, the contract is complete, and the docs match what the verifier actually runs. |
| Environment | It is pinned and self-contained, has no network, and no shortcut (reference code, tests, solution) is reachable from the agent's image. |
| Grading | The candidate runs unprivileged, the verifier decides the verdict, grading is deterministic, and scored inputs are unseen and cover the task. |
| Reward | The formula is sound and clamped, trivial submissions score 0, the oracle reaches full credit, faults are reported as faults (not as a score of 0), and per-case results are logged with reasons. |
| Task type | Re-implementation: outputs are reproducible in the target language and translators are blocked. Optimisation: anchors are frozen and versioned, and the proxy metric has been validated. |

## Why use both the judge and the rubric

The judge is broad and cheap per task, but it can be wrong in a pattern. The rubric audit is narrow and costs more, but each verdict can be checked by reading one line of a file. When the two disagree, that disagreement is the first thing to read.
