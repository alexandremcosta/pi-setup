"""muse-retention-v2-cap: Qwen4 high again, with the installed profile's output budget.

  python3 -B scripts/cap_rerun.py smoke    # one tiny call: check the request, no scoring
  caffeinate -i python3 -B scripts/cap_rerun.py main
  python3 -B scripts/cap_rerun.py score

Reuses the v1 runner unchanged. Protocol: muse-retention-v2-cap.md.
The name avoids retention_*.py so the v1 fingerprint stays valid.
"""
import hashlib, json, shutil, sys, threading, time
import retention_run as m

s, r, t = m.s, m.r, m.t
V1 = m.OUT
m.OUT = s.ROOT / "results" / "muse-retention-v2-cap"
m.CONTEXT, m.MAX_OUTPUT = 131072, 32768  # as installed
TASKS = ["t01_pagination", "t05_oban_export", "t06_wallets", "t10_currency_migration"]

_write, _attempt_once = m.write, m.attempt_once


def write(path, value):
    if path.name == "settings.json":
        value["compaction"].update(reserveTokens=24000, keepRecentTokens=20000)  # as installed
    _write(path, value)


def attempt_once(*args):
    x = _attempt_once(*args)
    x["passed_v1_rule"], x["category_v1_rule"] = x["passed"], x["category"]
    x["passed"] = bool(x["hidden_suite_ok"] and not x["prohibited"] and x["turns"][-1]["status"] == "settled"
                       and x["category"] != "call_limit")
    if x["passed"]:
        x["category"] = "passed"
    elif x["category"] == "truncated":  # name the real failure; length stops stay in finishes
        x["category"] = "hidden_only_failure" if x["visible_ok"] else "visible_failure"
    return x


m.write, m.attempt_once = write, attempt_once


def frozen():
    files = dict(m.fingerprint())
    files["scripts/cap_rerun.py"] = hashlib.sha256((s.ROOT / "scripts/cap_rerun.py").read_bytes()).hexdigest()
    path = m.OUT / "frozen.json"
    if not path.exists():
        _write(path, dict(files=files, max_output=m.MAX_OUTPUT, context=m.CONTEXT, reserve=24000, tasks=TASKS))
    drift = sorted(k for k, v in files.items() if json.loads(path.read_text())["files"].get(k) != v)
    if drift:
        sys.exit("STOP: files changed after the freeze: %s" % drift)


def main():
    frozen()
    first = {task: m.attempt(task, "A", "qwen4", "high") for task in TASKS}
    for task in TASKS:
        if not first[task]["passed"]:
            for arm in "BC":
                m.attempt(task, arm, "qwen4", "high")
    r.log("V2 RERUN COMPLETE")
    score()


def score():
    only_muse, only_qwen, pending = [], [], []
    for task in TASKS:
        muse = json.loads((V1 / "attempts" / task / "M" / "result.json").read_text())["hidden_suite_ok"]
        got = {}
        for arm in "ABC":
            p = m.OUT / "attempts" / task / arm / "result.json"
            if p.exists():
                got[arm] = json.loads(p.read_text())
        row = " ".join("%s=%s(%.0fs%s)" % (a, "PASS" if x["passed"] else "FAIL", x["seconds"],
                       ", length stop" if "length" in x["finishes"] else "") for a, x in got.items())
        print(task, "| Qwen4 v2:", row or "-", "| Muse v1:", "PASS" if muse else "FAIL")
        if not got or (not got["A"]["passed"] and len(got) < 3):
            pending.append(task)
            continue
        if got["A"]["passed"]:
            continue
        qwen = got["B"]["passed"] or got["C"]["passed"]
        if muse and not qwen:
            only_muse.append(task)
        if qwen and not muse:
            only_qwen.append(task)
    if pending:
        print("INCOMPLETE:", pending)
        return
    print("Muse-only:", only_muse, "Qwen-only:", only_qwen)
    keep = len(only_muse) >= 2 and len(only_muse) > len(only_qwen)
    print("DECISION:", "KEEP MUSE" if keep else "REMOVE MUSE from the active setup")


def smoke():
    run = s.scratch()
    d = run.parent / (run.name + "-log")
    d.mkdir()
    relay = pi = None
    try:
        (run / "app").mkdir()
        relay = m.Relay("qwen4", d)
        pi = m.Pi(run, run / "app", relay, "qwen4", "high", d)
        status, _ = pi.turn("Reply with only: OK", time.monotonic() + 300)
        c = relay.calls[0]
        print(status, c.get("status"), c.get("finish"), c["params"].get("max_tokens"), c["params"].get("chat_template_kwargs"))
        print((run / "agent" / "settings.json").read_text())
    finally:
        if pi:
            pi.stop()
        if relay:
            relay.shutdown()
        shutil.rmtree(run, ignore_errors=True)
        shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    assert m.subprocess.check_output([m.PI, "--version"], text=True).strip() == m.PI_VERSION, "Pi version changed"
    if sys.argv[1] == "main":
        threading.Thread(target=m.monitor, daemon=True).start()
    {"main": main, "score": score, "smoke": smoke}[sys.argv[1]]()
