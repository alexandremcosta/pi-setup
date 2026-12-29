"""Task trees. A model sees base + start + visible; hidden tests and references are added only for grading."""
import hashlib, shutil, sys
from pathlib import Path
import retention_sandbox as s
import retention_run_tests as r

TASKS = s.ROOT / "retention" / "tasks"
SCORED = sorted(p.name for p in TASKS.iterdir() if p.name.startswith("t"))
PILOT = "p0_coupons"
ORIGINS = ["base", "start", "visible"]

def overlay(src, dst):
    if src.exists():
        shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("deps", "_build"))

def build(task, dst, *extra):
    overlay(s.BUILD, dst)
    for part in ["start", "visible", *extra]:
        overlay(TASKS / task / part, dst)
    return dst

def protected(rel):
    return rel == "mix.exs" or rel.startswith(("config/", "test/", "deps/", "_build/"))

def digest(tree):
    return {str(p.relative_to(tree)): hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() and not p.is_symlink() else "special"
            for p in sorted(tree.rglob("*")) if not p.is_dir() or p.is_symlink()}

def verify(task, repeats=3):
    out = {}
    for label, extra in [("start_visible", []), ("start_hidden", ["hidden"]), ("reference", ["solution", "hidden"])]:
        tmp = s.scratch()
        try:
            tree = build(task, tmp / task, *extra)
            runs = [r.run_tree(tree) for _ in range(repeats if label == "reference" else 1)]
            out[label] = runs
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return out

if __name__ == "__main__":
    import json
    names = sys.argv[1:] or [PILOT, *SCORED]
    dest = s.ROOT / "results" / "muse-retention-v1" / "validation"
    dest.mkdir(parents=True, exist_ok=True)
    for name in names:
        res = verify(name)
        (dest / (name + ".json")).write_text(json.dumps(res, indent=1))
        ref = res["reference"]
        good = (all(x["ok"] for x in ref) and len({x["tests"] for x in ref}) == 1
                and not res["start_visible"][0]["ok"] and not res["start_hidden"][0]["ok"])
        r.log("VALIDATION", name, "OK" if good else "PROBLEM",
              "start:", res["start_hidden"][0]["failures"], "of", res["start_hidden"][0]["tests"], "fail;",
              "reference:", [(x["tests"], x["failures"]) for x in ref])
