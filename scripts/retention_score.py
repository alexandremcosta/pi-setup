"""Offline scoring of muse-retention-v1. Applies the frozen decision rule. No inference, no code execution."""
import json
from pathlib import Path
import retention_tasks as t
from retention_run import OUT

def load(task, arm):
    p = OUT / "attempts" / task / arm / "result.json"
    return json.loads(p.read_text()) if p.exists() else None

def cell(x):
    return "-" if x is None else "%s %.0fs" % ("PASS" if x["passed"] else x["category"], x["seconds"])

def main():
    rows = {task: {arm: load(task, arm) for arm in "ABCM"} for task in t.SCORED}
    failed, missing = [], []
    print("task | A | B | C | M")
    for task, row in rows.items():
        if row["A"] is None:
            missing.append(task + " A")
        elif not row["A"]["passed"]:
            failed.append(task)
            missing += [task + " " + a for a in "BCM" if row[a] is None]
        print(task, "|", " | ".join(cell(row[a]) for a in "ABCM"))
    done = [x for row in rows.values() for x in row.values() if x]
    print("\nA passed %d of %d; A failures: %s" % (len(t.SCORED) - len(failed), len(t.SCORED), failed))
    if missing:
        print("INCOMPLETE, no decision:", missing)
        return
    muse = [k for k in failed if rows[k]["M"]["passed"] and not (rows[k]["B"]["passed"] or rows[k]["C"]["passed"])]
    qwen = [k for k in failed if not rows[k]["M"]["passed"] and (rows[k]["B"]["passed"] or rows[k]["C"]["passed"])]
    both = [k for k in failed if rows[k]["M"]["passed"] and (rows[k]["B"]["passed"] or rows[k]["C"]["passed"])]
    neither = [k for k in failed if k not in muse + qwen + both]
    print("Muse-only:", muse, "\nQwen-only:", qwen, "\nboth:", both, "\nneither:", neither)
    for arm in "ABCM":
        xs = [x for row in rows.values() if (x := row[arm])]
        wins = sum(x["passed"] for x in xs)
        total = sum(x["seconds"] for x in xs)
        print("arm %s: %d/%d passed, %.0fs total, %s per pass, hidden-only failures %d, visible %d" % (
            arm, wins, len(xs), total, "%.0fs" % (total / wins) if wins else "n/a",
            sum(x["category"] == "hidden_only_failure" for x in xs), sum(not x["visible_ok"] for x in xs)))
    print("attempts:", len(done), "total seconds:", round(sum(x["seconds"] for x in done)))
    print("DECISION:", "KEEP MUSE" if len(muse) >= 2 and len(muse) > len(qwen) else "REMOVE MUSE FROM THE ACTIVE SETUP")

if __name__ == "__main__":
    main()
