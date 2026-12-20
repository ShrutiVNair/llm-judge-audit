# Synthetic sample data

Everything in this folder is made up. It exists only so the scripts can be run end to end. The task names, rewards, labels and findings are not from any real benchmark.

| Path | What it is |
|---|---|
| `judge-output/rollouts/<task>/<rollout>/label.json` | one judge label per trial (category, failure pattern, reward, reasoning) |
| `judge-output/verdicts/<task>/verdict.json` | one judge verdict per task (SHIP / REPAIR / REJECT, with findings) |
| `taskmap.tsv` | task id, group, display name (no header) |
| `tasks.txt` | task list for `run_judge_batch.sh` |
| `stub_judge.sh` | a stand-in judge that copies a verdict and logs a fake cost, so the batch runner can be tried with no model or token |

The data includes a planted pattern. Most tasks carry the same "Verifier needs a network it does not have" finding, so `false_alarm_check.py` has something to find. Two FN labels come from a 1.0 pass threshold on partial-credit rewards.
