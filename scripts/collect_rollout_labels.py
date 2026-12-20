"""Collect per-rollout labels written by an LLM-judge into one CSV.

The judge writes one JSON file per rollout. Each file is expected to hold some of these
fields (missing ones are left blank):

    reward, category (TP/FN/FP/TN), subcategory (the failure pattern),
    secondary_patterns (list), confidence, task_or_env_issue, reasoning,
    signal_summary: {adjusted_reward, would_flip}

Default layout:   <results_root>/<task>/<rollout>/label.json
Other layouts:    pass --pattern, e.g. "*/rollouts/*/*/failure_pattern.json". The task is
                  always the first path part under the root and the rollout the file's folder.

Usage:
    python3 collect_rollout_labels.py <results_root> [--pattern GLOB] [--out labels.csv]
"""
import argparse
import csv
import glob
import json
import os

FIELDS = ["task", "rollout", "reward", "category", "failure_pattern", "secondary_patterns", "confidence",
          "adjusted_reward", "would_flip", "task_or_env_issue", "reasoning"]


def collect(root, pattern):
    rows = []
    for path in sorted(glob.glob(os.path.join(root, pattern))):
        rel = os.path.relpath(path, root).split(os.sep)
        with open(path) as fh:
            d = json.load(fh)
        ss = d.get("signal_summary") or {}
        rows.append({
            "task": rel[0],
            "rollout": rel[-2],
            "reward": d.get("reward"),
            "category": d.get("category"),
            "failure_pattern": d.get("subcategory"),
            "secondary_patterns": ", ".join(map(str, d.get("secondary_patterns") or [])),
            "confidence": d.get("confidence"),
            "adjusted_reward": ss.get("adjusted_reward"),
            "would_flip": ss.get("would_flip"),
            "task_or_env_issue": d.get("task_or_env_issue"),
            "reasoning": d.get("reasoning"),
        })
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", help="folder the judge wrote its results to")
    ap.add_argument("--pattern", default="*/*/label.json", help="glob under root for one label file per rollout")
    ap.add_argument("--out", default="rollout_labels.csv")
    a = ap.parse_args()

    rows = collect(a.root, a.pattern)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rollouts -> {a.out}")


if __name__ == "__main__":
    main()
