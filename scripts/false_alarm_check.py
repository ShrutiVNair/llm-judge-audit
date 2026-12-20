"""What-if check: how would the judge's task verdicts change if one suspected false alarm were ignored?

Use it after you have checked a recurring finding against the evidence (trial logs, the task's own
files) and believe it is wrong. The script removes the matching findings, re-derives each task's
verdict and failing dimensions, and lists the tasks that change.

The verdict rule here is deliberately simple and explicit:
    any counted blocker -> REJECT, else any counted major -> REPAIR, else SHIP
A dimension fails when it has at least one counted blocker or major finding. If a verdict file has a
"counted_findings" list of ids, only those count; otherwise every blocker/major finding counts.

Real judges may use a different rule. The script first reports how often this rule reproduces the
judge's own verdicts. If agreement is low, treat the what-if numbers with care.

Usage:
    python3 false_alarm_check.py <results_root> --exclude-title "needs a network"
    python3 false_alarm_check.py <results_root> --exclude-id S2 --exclude-id S3
"""
import argparse
import glob
import json
import os
import re


def counted(findings, counted_ids):
    out = [f for f in findings if f.get("severity") in ("blocker", "major")]
    if counted_ids is not None:
        out = [f for f in out if f.get("id") in counted_ids]
    return out


def verdict_of(findings):
    if any(f["severity"] == "blocker" for f in findings):
        return "REJECT"
    if any(f["severity"] == "major" for f in findings):
        return "REPAIR"
    return "SHIP"


def failing_dims(findings):
    return {f.get("dimension") for f in findings if f.get("dimension")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root")
    ap.add_argument("--filename", default="verdict.json")
    ap.add_argument("--exclude-title", help="regex matched (case-insensitive) against each finding's title")
    ap.add_argument("--exclude-id", action="append", default=[], help="finding id to ignore (repeatable)")
    a = ap.parse_args()
    if not a.exclude_title and not a.exclude_id:
        ap.error("give --exclude-title and/or --exclude-id")
    pat = re.compile(a.exclude_title, re.I) if a.exclude_title else None

    def is_excluded(f):
        return (pat is not None and pat.search(f.get("title") or "")) or f.get("id") in a.exclude_id

    tasks = agree = 0
    flips, lost_dims, hit = [], [], 0
    for path in sorted(glob.glob(os.path.join(a.root, "*", a.filename))):
        with open(path) as fh:
            d = json.load(fh)
        if d.get("dry_run"):
            continue
        tasks += 1
        task = os.path.basename(os.path.dirname(path))
        ids = d.get("counted_findings")
        ids = set(ids) if ids is not None else None
        before = counted(d.get("findings") or [], ids)
        after = [f for f in before if not is_excluded(f)]
        if len(after) != len(before):
            hit += 1
        v_rule, v_after = verdict_of(before), verdict_of(after)
        agree += v_rule == d.get("verdict")
        if v_after != v_rule:
            flips.append((task, v_rule, v_after))
        elif failing_dims(before) - failing_dims(after):
            lost_dims.append((task, sorted(failing_dims(before) - failing_dims(after))))

    print(f"tasks: {tasks}; rule reproduces the judge's verdict on {agree} of {tasks}")
    print(f"tasks with at least one excluded finding: {hit}")
    print(f"verdict would change on {len(flips)} task(s):")
    for t, b, af in flips:
        print(f"  {t}: {b} -> {af}")
    print(f"verdict unchanged but a failing dimension would clear on {len(lost_dims)} more task(s):")
    for t, dims in lost_dims:
        print(f"  {t}: {', '.join(dims)}")


if __name__ == "__main__":
    main()
