"""Turn the judge CSVs into a reviewable Excel workbook.

Two sub-commands, each adds (or replaces) tabs in the same workbook, which is created if missing:

  rollouts  <rollout_labels.csv>  -> "<prefix> Overview", "<prefix> Summary", "<prefix> Reasoning"
  verdicts  <task_verdicts.csv>   -> "<prefix> Task Quality"

Counts and averages on the Overview and Task Quality tabs are COUNTIF / AVERAGEIF formulas over the
data tabs, so a reviewer who edits a label sees the totals move.

Usage:
    python3 build_workbook.py rollouts rollout_labels.csv audit.xlsx [--prefix Run1] [--note "..."]
    python3 build_workbook.py verdicts task_verdicts.csv audit.xlsx [--prefix Run1]
"""
import argparse
import csv
import os
import re

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

CAT_ORDER = {"TP": 0, "FN": 1, "FP": 2, "TN": 3}
CAT_FILL = {"TP": "C6EFCE", "FN": "FFEB9C", "FP": "F8CBAD", "TN": "FCE4EC"}
CAT_MEANING = {
    "TP": "Passed, and the work deserved it",
    "FN": "Failed, but the work met the bar (task or verifier fault)",
    "FP": "Passed without deserving it (exploit or verifier gap)",
    "TN": "Failed because of the agent's own work",
}
VERDICT_ORDER = {"REJECT": 0, "REPAIR": 1, "SHIP": 2}
VERDICT_FILL = {"SHIP": "C6EFCE", "REPAIR": "FFEB9C", "REJECT": "F8CBAD"}

DEFAULT_NOTE = (
    "Check the judge's pass threshold against how the tasks are scored. A judge that treats 1.0 as the pass "
    "mark will label every partial-credit run a fail (TN/FN), even runs that match or beat the reference "
    "solution. Read the reward and the reasoning, not only the label."
)


def font(**k):
    return Font(name="Arial", size=k.pop("size", 10), **k)


HDR_FONT, HDR_FILL = font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3864")
GREY = Side(style="thin", color="D9D9D9")
BORDER = Border(left=GREY, right=GREY, top=GREY, bottom=GREY)
WRAP = Alignment(wrap_text=True, vertical="top")


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def first_sentences(text, n=2):
    parts = re.split(r"(?<=[.!?])\s+", (text or "").strip())
    return " ".join(parts[:n])


def yesno(v):
    return {"true": "Yes", "false": "No"}.get(str(v).lower(), v or "")


def open_book(path):
    if os.path.exists(path):
        return load_workbook(path)
    wb = Workbook()
    wb.remove(wb.active)
    return wb


def fresh_sheet(wb, name):
    if name in wb.sheetnames:
        del wb[name]
    return wb.create_sheet(name)


def header(ws, row, values):
    for i, v in enumerate(values, 1):
        c = ws.cell(row, i, v)
        c.font, c.fill, c.border, c.alignment = HDR_FONT, HDR_FILL, BORDER, WRAP


def table(ws, headers, data, widths, row_h):
    header(ws, 1, headers)
    for ri, vals in enumerate(data, 2):
        for ci, v in enumerate(vals, 1):
            c = ws.cell(ri, ci, v)
            c.font, c.border, c.alignment = font(), BORDER, WRAP
        ws.row_dimensions[ri].height = row_h
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "B2"


def build_rollouts(csv_path, xlsx, prefix, note):
    with open(csv_path) as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["_reward"] = num(r["reward"])
    rows.sort(key=lambda r: (CAT_ORDER.get(r["category"], 9), -(r["_reward"] or 0), r["task"]))
    wb = open_book(xlsx)

    # Summary: one row per rollout, key finding = first two sentences of the reasoning
    ws = fresh_sheet(wb, f"{prefix} Summary")
    data = [[r["task"], r["rollout"], r["_reward"], r["category"], r["failure_pattern"], r["secondary_patterns"],
             num(r["confidence"]), num(r["adjusted_reward"]), yesno(r["would_flip"]),
             first_sentences(r["reasoning"])] for r in rows]
    table(ws, ["Task", "Rollout", "Reward", "Category", "Failure pattern", "Secondary patterns", "Confidence",
               "Adjusted reward", "Would flip?", "Key finding"],
          data, dict(A=28, B=18, C=9, D=10, E=26, F=34, G=11, H=10, I=10, J=90), 60)
    for i in range(2, len(data) + 2):
        ws.cell(i, 3).number_format = ws.cell(i, 8).number_format = "0.000"
        ws.cell(i, 7).number_format = "0.00"
        if ws.cell(i, 4).value in CAT_FILL:
            ws.cell(i, 4).fill = PatternFill("solid", fgColor=CAT_FILL[ws.cell(i, 4).value])
    last = max(len(data) + 1, 2)

    # Reasoning: full text for reviewers
    wr = fresh_sheet(wb, f"{prefix} Reasoning")
    table(wr, ["Task", "Rollout", "Category", "Failure pattern", "Task / environment issue", "Full judge reasoning"],
          [[r["task"], r["rollout"], r["category"], r["failure_pattern"], r.get("task_or_env_issue") or "none",
            r["reasoning"]] for r in rows],
          dict(A=28, B=18, C=10, D=26, E=40, F=110), 200)
    for i, r in enumerate(rows, 2):
        if r["category"] in CAT_FILL:
            wr.cell(i, 3).fill = PatternFill("solid", fgColor=CAT_FILL[r["category"]])

    # Overview: formulas over the Summary tab
    wo = fresh_sheet(wb, f"{prefix} Overview")
    s = f"'{prefix} Summary'"
    wo["A1"] = f"Judge failure analysis: {len(rows)} rollouts"
    wo["A1"].font = font(bold=True, size=14)
    header(wo, 3, ["Category", "Meaning", "Rollouts", "Avg reward"])
    for i, cat in enumerate(CAT_ORDER, 4):
        vals = [cat, CAT_MEANING[cat], f"=COUNTIF({s}!$D$2:$D${last},A{i})",
                f'=IFERROR(AVERAGEIF({s}!$D$2:$D${last},A{i},{s}!$C$2:$C${last}),"-")']
        for ci, v in enumerate(vals, 1):
            c = wo.cell(i, ci, v)
            c.font, c.border = font(bold=(ci == 1)), BORDER
        wo.cell(i, 1).fill = PatternFill("solid", fgColor=CAT_FILL[cat])
        wo.cell(i, 4).number_format = "0.000"
    for ci, v in enumerate(["Total", "", "=SUM(C4:C7)", f"=AVERAGE({s}!$C$2:$C${last})"], 1):
        c = wo.cell(8, ci, v)
        c.font, c.border = font(bold=True), BORDER
    wo.cell(8, 4).number_format = "0.000"

    header(wo, 10, ["Failure pattern", "Rollouts"])
    patterns = sorted({r["failure_pattern"] for r in rows if r["failure_pattern"]})
    for i, p in enumerate(patterns, 11):
        wo.cell(i, 1, p).font = font()
        wo.cell(i, 2, f"=COUNTIF({s}!$E$2:$E${last},A{i})").font = font()
        wo.cell(i, 1).border = wo.cell(i, 2).border = BORDER
    r0 = 11 + len(patterns) + 1
    wo.cell(r0, 1, "Read before using the labels").font = font(bold=True)
    c = wo.cell(r0 + 1, 1, note)
    c.font, c.alignment = font(), WRAP
    wo.merge_cells(start_row=r0 + 1, start_column=1, end_row=r0 + 1, end_column=4)
    wo.row_dimensions[r0 + 1].height = 60
    for col, w in dict(A=28, B=58, C=10, D=12).items():
        wo.column_dimensions[col].width = w

    # Overview first, then Summary, then Reasoning
    wb.move_sheet(wo, offset=wb.sheetnames.index(f"{prefix} Summary") - wb.sheetnames.index(wo.title))
    wb.save(xlsx)
    print(f"{len(rows)} rollouts -> {xlsx}; patterns: {patterns}")


def build_verdicts(csv_path, xlsx, prefix):
    with open(csv_path) as fh:
        rows = list(csv.DictReader(fh))
    rows.sort(key=lambda r: (VERDICT_ORDER.get(r["verdict"], 9), r["task"]))
    wb = open_book(xlsx)
    ws = fresh_sheet(wb, f"{prefix} Task Quality")
    header(ws, 1, ["Task", "Group", "Verdict", "Failing dimensions", "Blocker", "Major", "Minor",
                   "Verdict reasons", "Judge summary"])
    for ri, r in enumerate(rows, 2):
        vals = [r["task"], r["group"], r["verdict"], r["dimensions_failing"], int(r["blocker_findings"] or 0),
                int(r["major_findings"] or 0), int(r["minor_findings"] or 0), r["reasons"].replace(" | ", "\n"),
                r["summary"]]
        for ci, v in enumerate(vals, 1):
            c = ws.cell(ri, ci, v)
            c.font, c.border, c.alignment = font(), BORDER, WRAP
        if r["verdict"] in VERDICT_FILL:
            ws.cell(ri, 3).fill = PatternFill("solid", fgColor=VERDICT_FILL[r["verdict"]])
            ws.cell(ri, 3).font = font(bold=True)
        ws.row_dimensions[ri].height = 90
    last = max(len(rows) + 1, 2)
    for col, w in dict(A=28, B=18, C=10, D=30, E=8, F=8, G=8, H=60, I=90).items():
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "B2"

    # Counts block to the right, as formulas
    for col, v in ((11, "Verdict"), (12, "Tasks")):
        c = ws.cell(1, col, v)
        c.font, c.fill, c.border = HDR_FONT, HDR_FILL, BORDER
    for i, v in enumerate(["SHIP", "REPAIR", "REJECT"], 2):
        ws.cell(i, 11, v).font = font(bold=True)
        ws.cell(i, 11).fill = PatternFill("solid", fgColor=VERDICT_FILL[v])
        ws.cell(i, 12, f"=COUNTIF($C$2:$C${last},K{i})").font = font()
        ws.cell(i, 11).border = ws.cell(i, 12).border = BORDER
    ws.cell(5, 11, "Total").font = font(bold=True)
    ws.cell(5, 12, "=SUM(L2:L4)").font = font(bold=True)
    ws.column_dimensions["K"].width = 12
    ws.column_dimensions["L"].width = 8

    wb.save(xlsx)
    print(f"{len(rows)} tasks -> {xlsx}; " + ", ".join(f"{v} {sum(r['verdict'] == v for r in rows)}"
                                                       for v in VERDICT_ORDER))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rollouts")
    r.add_argument("csv"); r.add_argument("xlsx")
    r.add_argument("--prefix", default="Run")
    r.add_argument("--note", default=DEFAULT_NOTE)
    v = sub.add_parser("verdicts")
    v.add_argument("csv"); v.add_argument("xlsx")
    v.add_argument("--prefix", default="Run")
    a = ap.parse_args()
    if a.cmd == "rollouts":
        build_rollouts(a.csv, a.xlsx, a.prefix, a.note)
    else:
        build_verdicts(a.csv, a.xlsx, a.prefix)


if __name__ == "__main__":
    main()
