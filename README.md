# Evaluating the evaluator: auditing an LLM-judge on a coding benchmark

I ran an LLM-judge over every accepted task in a long-horizon coding benchmark. Then I checked the judge's verdicts against the trial evidence. It had a systematic false alarm and a threshold mismatch, and both were then fixed.

This repository has the summary and aggregation scripts I wrote for that audit (generalised, with synthetic sample data), and a write-up of the method. The judge tool, the benchmark tasks and the real results belong to my employer and are not included.

## Context

Deccan AI builds coding benchmarks for frontier model labs. FrontierSWE is a benchmark of long-horizon tasks: each one keeps an agent busy for hours, is graded by a hidden verifier, and gives partial credit from 0 to 1. Before a task is delivered, someone has to decide whether it is fit to score agents.

An internal LLM-judge analysis tool helps with that decision. It reads a task and its agent trials and gives two kinds of output:

- **Failure analysis (per trial):** why did this run pass or fail, and was that the agent's fault or the task's? Each run gets a label: TP, FN, FP or TN.
- **Task analysis (per task):** is the instruction clear, does the verifier check what the instruction asks, is it hard to game, is the environment right? Each task gets a verdict: SHIP, REPAIR or REJECT.

## Problem

A judge is only useful if its verdicts can be trusted. If it raises the same false alarm on every task, reviewers either waste time on non-issues or learn to ignore it, and then they miss the real findings. The question was: on our accepted tasks, is the judge right, and where it is wrong, is it wrong in a pattern?

## What I built and my role

**Role:** led the audit and ran it with AI assistance. I scoped the run, chose which tasks were in scope, wrote the handoff and fix briefs that coding agents (Claude Code) worked from on shared infrastructure, checked the judge's findings against the evidence, and decided what to act on. The summary scripts in this repo were written with Claude Code at my direction. The judge tool itself is not my code.

What I did:

1. **Scoped the run.** I chose the accepted tasks to audit and the latest trial for each, and set a spend cap and a stop rule before the expensive run.
2. **Ran both analyses at batch scale.** The runs were parallel and resumable, with a budget cap and an automatic stop when a token or spend limit fails (`scripts/run_judge_batch.sh`).
3. **Aggregated the output** into CSVs and a review workbook with formula-driven counts (`collect_*.py`, `build_workbook.py`).
4. **Checked the judge against the evidence.** For every recurring finding I read the trial logs and the task files. Two systematic problems came out of that (see Results).
5. **Measured the impact of the false alarm.** I re-derived the verdicts without it to see how many tasks it changed (`false_alarm_check.py`).
6. **Directed the repair round.** Coding agents fixed real findings in server-side copies of the tasks, under a written brief, and each fix was re-checked with the oracle and no-op gates (`run_gates.sh`, `gate_table.sh`).
7. **Ran per-task QC rubric audits.** Each task was checked against a 35-criterion rubric with severity tiers, and every verdict cited a file and line. See [docs/qc-rubric-method.md](docs/qc-rubric-method.md).

## Architecture

```mermaid
flowchart LR
    T[Accepted tasks<br/>+ latest agent trial] --> R[run_judge_batch.sh<br/>parallel, resumable,<br/>spend cap, stop flag]
    R --> J1[Judge: failure analysis<br/>per trial, TP/FN/FP/TN]
    R --> J2[Judge: task analysis<br/>per task, SHIP/REPAIR/REJECT]
    J1 --> C1[collect_rollout_labels.py]
    J2 --> C2[collect_task_verdicts.py]
    C1 --> W[build_workbook.py<br/>Overview / Summary /<br/>Reasoning / Task Quality]
    C2 --> W
    C2 --> H[Human check of recurring findings<br/>against trial logs and task files]
    H --> F[false_alarm_check.py<br/>what-if without the false alarm]
    H --> B[Fix brief to coding agents<br/>server-side copies only]
    B --> G[run_gates.sh<br/>oracle reaches threshold,<br/>no-op scores 0]
    G --> R
```

## Stack

Python (csv, json, openpyxl), Bash (xargs-based parallel runner), Harbor (task format and oracle / no-op gates), Claude Code (headless, as the judge's analyst and as the fixing agent), Excel workbooks for review.

## Results

These are aggregate numbers from the audit of 24 accepted tasks, with one trial per task.

**Failure analysis (per trial):**

| Label | Tasks |
|---|--:|
| TP (passed, deserved it) | 0 |
| FN (failed, but the work met the bar) | 4 |
| FP (passed without deserving it) | 0 |
| TN (failed on the agent's own work) | 20 |

Mean reward: 0.494.

**Task analysis (per task):** 0 SHIP, 23 REPAIR, 1 REJECT. Every accepted task still had defects that could be fixed.

**What the audit found about the judge:**

- **A systematic false alarm.** A static keyword check flagged verifiers as "needing a network they do not have". On every task checked, the trial evidence refuted it. In one case it had matched a comment about checking that the network is *unreachable*. The finding still counted toward the verdict. Without it, **3 tasks would have been SHIP, and 7 more would have lost a verifier-soundness failure.** This was fixed in the tool.
- **A threshold mismatch.** The judge used 1.0 as the pass mark, but these tasks give partial credit. So every trial was labelled a fail, even runs that matched or beat the reference solution. Most `verifier_too_strict` labels were caused by this, not by real verifier bugs. The fix was to have the tool read each task's own oracle threshold from its metadata.
- **Real issues it did catch.** These included a copy of reference-solution code readable from the agent's image, instruction requirements that no test checked, and a reward that depended on grader machine load.

**QC rubric audit example:** 30 pass, 4 fail and 1 not applicable across 35 criteria, with every verdict cited to file and line.

A follow-up run on a larger task set was planned. I do not report its results here.

## What I learned

- **Audit the judge before trusting the dashboard.** One wrong rule repeated across every task looks like a pattern in the data. It is really a pattern in the tool.
- **Check the pass mark against the scoring.** A binary threshold on a partial-credit benchmark makes every label wrong in the same direction.
- **Measure what a false alarm costs.** "3 tasks flip to SHIP" was what got the fix prioritised. "This check looks noisy" would not have.
- **Coding agents on shared infrastructure need a written contract.** Scoped folders, no commits, no credential reads, and a spend gate before the expensive step. See [docs/agent-handoff-pattern.md](docs/agent-handoff-pattern.md).

## Repo layout

```
scripts/
  run_judge_batch.sh        parallel, resumable judge runner with a spend cap and stop flag
  collect_rollout_labels.py per-trial judge labels -> CSV
  collect_task_verdicts.py  per-task judge verdicts -> CSV
  build_workbook.py         CSVs -> review workbook (formula-driven counts)
  false_alarm_check.py      what-if: verdicts with a suspected false alarm removed
  run_gates.sh              Harbor oracle / no-op gates after a fix
  gate_table.sh             newest gate result per task
sample/                     synthetic judge output (6 made-up tasks) and a stub judge
docs/
  method.md                 the two analyses, labels, and how I checked the judge
  qc-rubric-method.md       per-task rubric audits with severity tiers and evidence
  agent-handoff-pattern.md  SOP for running coding agents on shared infrastructure
  templates/                handoff and fix-brief templates
```

## How to run

```bash
pip install -r requirements.txt
cd sample

# 1. aggregate judge output
python3 ../scripts/collect_rollout_labels.py judge-output/rollouts --out labels.csv
python3 ../scripts/collect_task_verdicts.py judge-output/verdicts --taskmap taskmap.tsv --out verdicts.csv

# 2. build the review workbook
python3 ../scripts/build_workbook.py rollouts labels.csv audit.xlsx --prefix Demo
python3 ../scripts/build_workbook.py verdicts verdicts.csv audit.xlsx --prefix Demo

# 3. what-if: drop the suspected false alarm
python3 ../scripts/false_alarm_check.py judge-output/verdicts --exclude-title "needs a network"

# 4. the batch runner, with a stub judge (no model, no token)
WS=$PWD/judge-ws TASKS_FILE=tasks.txt BUDGET=0.35 \
  JUDGE_CMD="bash $PWD/stub_judge.sh {task} {out}" bash ../scripts/run_judge_batch.sh
cat judge-ws/logs/progress.txt     # the budget cap stops new tasks after four
```

To use a real judge, set `JUDGE_CMD` to its command line with `{task}` and `{out}` placeholders. The judge reads its own token from its own env file. These scripts never read or print credentials.

All data in `sample/` is synthetic.

---

By [Shruti Vinod Nair](https://github.com/ShrutiVNair) · Portfolio: [shrutivnair.vercel.app](https://shrutivnair.vercel.app) · [LinkedIn](https://www.linkedin.com/in/shrutivnair/)
