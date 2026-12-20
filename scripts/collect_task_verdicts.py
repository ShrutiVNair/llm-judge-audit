"""Collect per-task quality verdicts written by an LLM-judge into one CSV.

The judge writes one JSON file per task with (at least):

    verdict: SHIP | REPAIR | REJECT
    reasons: [str], dimensions_failing: [str], summary: str
    findings: [{id, severity (blocker/major/minor/info), dimension, title, ...}]

Files with "dry_run": true are skipped.

Default layout:   <results_root>/<task>/verdict.json   (change with --filename)

An optional task map (TSV, no header: task_id<TAB>group<TAB>display_name) adds a display
name and a group column, e.g. the branch or batch the task came from.

Usage:
    python3 collect_task_verdicts.py <results_root> [--taskmap map.tsv] [--out verdicts.csv]
"""
import argparse
import csv
import glob
import json
import os

ORDER = {"REJECT": 0, "REPAIR": 1, "SHIP": 2}
FIELDS = ["task", "group", "task_id", "verdict", "reasons", "dimensions_failing", "blocker_findings",
          "major_findings", "minor_findings", "summary"]


def read_taskmap(path):
    m = {}
    if not path:
        return m
    with open(path) as fh:
        for line in fh:
            if line.strip():
                task_id, group, short = line.rstrip("\n").split("\t")
                m[task_id] = (short, group)
    return m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root")
    ap.add_argument("--filename", default="verdict.json")
    ap.add_argument("--taskmap")
    ap.add_argument("--out", default="task_verdicts.csv")
    a = ap.parse_args()

    names = read_taskmap(a.taskmap)
    rows = []
    for path in sorted(glob.glob(os.path.join(a.root, "*", a.filename))):
        with open(path) as fh:
            d = json.load(fh)
        if d.get("dry_run"):
            continue
        task_id = os.path.basename(os.path.dirname(path))
        short, group = names.get(task_id, (task_id, ""))
        finds = d.get("findings") or []
        sev = lambda s: sum(1 for f in finds if f.get("severity") == s)
        rows.append({
            "task": short, "group": group, "task_id": task_id, "verdict": d.get("verdict"),
            "reasons": " | ".join(d.get("reasons") or []),
            "dimensions_failing": ", ".join(d.get("dimensions_failing") or []),
            "blocker_findings": sev("blocker"), "major_findings": sev("major"), "minor_findings": sev("minor"),
            "summary": d.get("summary") or "",
        })

    rows.sort(key=lambda r: (ORDER.get(r["verdict"], 9), r["task"]))
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    counts = {v: sum(r["verdict"] == v for r in rows) for v in ORDER}
    print(f"{len(rows)} tasks -> {a.out}  {counts}")


if __name__ == "__main__":
    main()
