"""head2head-v1: Muse low against Qwen4 high, one attempt each, identical settings. Protocol: head2head.md.

  python3 -B scripts/head2head.py validate
  caffeinate -i python3 -B scripts/head2head.py main
  python3 -B scripts/head2head.py blind     # anonymised patches for grading
  python3 -B scripts/head2head.py score     # needs results/head2head-v1/grades.json
"""
import hashlib, json, random, shutil, statistics, subprocess, sys, threading
import cap_rerun as c  # same settings and pass rule as the v2 rerun

m, s, r, t = c.m, c.s, c.r, c.t
V1 = c.V1
V2 = s.ROOT / "results" / "muse-retention-v2-cap"
OUT = m.OUT = s.ROOT / "results" / "head2head-v1"
SMALL = s.ROOT / "retention" / "small"
BIG, TINY = list(t.SCORED), sorted(p.name for p in SMALL.iterdir())
MODELS = {"muse": "low", "qwen4": "high"}
COMPLEX = t.TASKS
FROM_V2 = c.TASKS  # Qwen4 already ran these with these settings (arm A)


def use(task):
    t.TASKS = SMALL if task in TINY else COMPLEX


def validate():
    (OUT / "validation").mkdir(parents=True, exist_ok=True)
    for task in BIG:
        shutil.copy(V1 / "validation" / (task + ".json"), OUT / "validation")
    for task in TINY:
        use(task)
        x = t.verify(task)
        (OUT / "validation" / (task + ".json")).write_text(json.dumps(x, indent=1))
        ref = x["reference"]
        good = all(y["ok"] for y in ref) and len({y["tests"] for y in ref}) == 1 and not x["start_visible"][0]["ok"] and not x["start_hidden"][0]["ok"]
        print(task, "OK" if good else "PROBLEM", [(y["tests"], y["failures"]) for y in ref], x["start_hidden"][0]["failures"])


def result_path(task, model):
    if model == "qwen4" and task in FROM_V2:
        return V2 / "attempts" / task / "A"
    return OUT / "attempts" / task / model


def freeze():
    files = [s.ROOT / "scripts/head2head.py", s.ROOT / "scripts/cap_rerun.py", s.ROOT / "scripts/retention_run.py",
             s.ROOT / "head2head.md", *sorted(p for p in SMALL.rglob("*") if p.is_file())]
    now = {str(p.relative_to(s.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    path = OUT / "frozen.json"
    if not path.exists():
        path.write_text(json.dumps(now, indent=1))
    if json.loads(path.read_text()) != now:
        sys.exit("STOP: files changed after the freeze")


def main():
    freeze()
    for i, task in enumerate(TINY + BIG):
        for model in (("muse", "qwen4") if i % 2 == 0 else ("qwen4", "muse")):
            if result_path(task, model).parent.parent == V2 / "attempts":
                continue
            use(task)
            m.attempt(task, model, model, MODELS[model])
    for model in ("muse",):
        subprocess.run([sys.executable, "-B", str(s.ROOT / "scripts/context_probe.py"), model, "121000"])
    r.log("HEAD2HEAD COMPLETE")


def blind():
    d = OUT / "blind"
    d.mkdir(exist_ok=True)
    items = [(task, model) for task in TINY + BIG for model in MODELS if (result_path(task, model) / "result.json").exists()]
    random.SystemRandom().shuffle(items)
    items.sort(key=lambda x: x[0])  # stable: model order within a task stays random
    names = {}
    for n, (task, model) in enumerate(items):
        name = "%s-%02d" % (task, n)
        names[name] = [task, model]
        shutil.copyfile(result_path(task, model) / "patch.diff", d / (name + ".diff"))
    (d / "map.json").write_text(json.dumps(names))
    print(" ".join(names))


def score():
    names = json.loads((OUT / "blind/map.json").read_text())
    grades = json.loads((OUT / "grades.json").read_text())  # {blind name: good|fair|poor}
    graded = {tuple(v): grades[k] for k, v in names.items() if k in grades}
    totals = {}
    for label, tasks in (("complex", BIG), ("small", TINY)):
        print("\n" + label)
        for model in MODELS:
            rows = []
            for task in tasks:
                p = result_path(task, model) / "result.json"
                if not p.exists():
                    print("INCOMPLETE", task, model)
                    return
                x = json.loads(p.read_text())
                rows.append(x)
                print("  %-24s %-6s %s %5.0fs %s" % (task, model, "PASS" if x["passed"] else "FAIL", x["seconds"], graded.get((task, model), "-")))
            totals[label, model] = dict(passed=sum(x["passed"] for x in rows), seconds=sum(x["seconds"] for x in rows),
                                        median=statistics.median(x["seconds"] for x in rows),
                                        times=[x["seconds"] for x in rows],
                                        poor=sum(graded.get((task, model)) == "poor" for task in tasks),
                                        good=sum(graded.get((task, model)) == "good" for task in tasks))
            print(" ", model, {k: v for k, v in totals[label, model].items() if k != "times"})
    a, b = totals["complex", "muse"], totals["complex", "qwen4"]
    if abs(a["passed"] - b["passed"]) >= 2:
        default = "muse" if a["passed"] > b["passed"] else "qwen4"
    else:
        default, other = ("muse", "qwen4") if a["seconds"] < b["seconds"] else ("qwen4", "muse")
        if totals["complex", default]["poor"] - totals["complex", other]["poor"] >= 2:
            default = other
    print("\nDEFAULT:", default)
    quick = None
    for model, other in (("muse", "qwen4"), ("qwen4", "muse")):
        x, y = totals["small", model], totals["small", other]
        if x["passed"] == len(TINY) and x["median"] <= 0.75 * y["median"] and sum(p < q for p, q in zip(x["times"], y["times"])) >= 2:
            quick = model
    print("SMALL TASKS:", quick or "no clear winner; use the default")


if __name__ == "__main__":
    assert subprocess.check_output([m.PI, "--version"], text=True).strip() == m.PI_VERSION, "Pi version changed"
    if sys.argv[1] == "main":
        threading.Thread(target=m.monitor, daemon=True).start()
    {"validate": validate, "main": main, "blind": blind, "score": score}[sys.argv[1]]()
