# Method: auditing an LLM-judge on a partial-credit coding benchmark

## Two questions, two analyses

| | Failure analysis | Task analysis |
|---|---|---|
| Unit | one agent trial (rollout) | one task |
| Question | Why did this run pass or fail? Agent's fault or task's fault? | Is this task fit to score agents? |
| Output | TP / FN / FP / TN + failure pattern + reasoning | SHIP / REPAIR / REJECT + findings by severity and dimension |
| Typical dimensions | n/a | instruction quality, instruction-verifier alignment, fairness, verifier soundness, reward-hacking resistance, environment, solvability and difficulty |

Label meanings:

- **TP**: passed, and the work deserved it.
- **FN**: failed, but the work met the bar. This is a task or verifier fault.
- **FP**: passed without deserving it. This is an exploit or a verifier gap, and the most serious kind of label for a benchmark.
- **TN**: failed because of the agent's own work.

## Running it

1. **Scope.** Fix the task list and the exact trial for each task (the latest run, on the latest task version). Write it down so the run can be repeated.
2. **Probe first.** Run one task and read its cost. Multiply by the task count, then set a budget cap.
3. **Batch with a cap and a stop rule.** No new task starts once logged spend reaches the cap. If a log shows an auth or spend-limit error, a stop flag is set and the remaining tasks are skipped instead of failing one by one. Finished work is cached, so a re-run carries on where it stopped.
4. **Keep inputs inside the model's limits.** Very large verifier output files are not passed to the judge. Record which files were left out, because findings about them may be missing.

## Checking the judge

Treat the judge's output as a set of claims, not a set of facts.

1. **Group the findings by title and id across tasks.** If a finding shows up on nearly every task, it is either a real systemic problem or a systemic false alarm. Either way it is the first thing to look at.
2. **Verify each recurring finding against evidence.** Read the file and line it cites, and the trial logs. If the trial ran fine under the condition the finding says is broken, the finding is refuted.
3. **Check the judge's assumptions against the benchmark's scoring.** The judge here assumed a binary pass at reward 1.0. The benchmark gives partial credit and sets a per-task oracle threshold. So every trial was labelled a fail, even runs that beat the reference. The labels were biased in one direction for every task.
4. **Measure the impact.** Re-derive the verdicts with the false alarm removed (`scripts/false_alarm_check.py`). Report how many tasks change verdict and how many lose a failing dimension. A concrete count is what gets a tool fix prioritised.
5. **Separate real findings from noise in the report.** List the real issues worth acting on next to the caveats, so the noise does not hide them.

## Acting on the findings

- Real findings were fixed in **copies** of the tasks on a shared server, by coding agents working from a written fix brief (see `agent-handoff-pattern.md`). Nothing was pushed to the task repositories during the audit.
- Every fix that could change grading was re-checked with the **gates**: the reference solution must still reach its threshold and a no-op submission must still score 0 (`scripts/run_gates.sh`).
- Findings judged to be false alarms were recorded with the reason, per task. They were not silently dropped.
- Where something was shared with the agent on purpose (a self-check tool, public data), the task declared it in its metadata with a checkable reason. The judge then showed it to the analyst as declared instead of flagging a leak.
- After the fixes and gates, task analysis was re-run on the changed tasks and a before/after table was produced.

## Caveats to state in any report

- With one trial per task, the failure labels describe that trial, not the task's typical behaviour.
- Labels from a judge with a binary threshold on partial-credit tasks must be read with the reward and the reasoning.
- Findings about files that were too large to give the judge may be missing.
