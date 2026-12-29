"""muse-retention-v1 runner. Resumable: a finished attempt (result.json) is never repeated.

  caffeinate -i python3 -B scripts/retention_run.py pilot
  caffeinate -i python3 -B scripts/retention_run.py main

Pi runs inside sandbox-exec and can reach only its scratch directory and this process's relay.
Model-written code runs only through retention_run_tests (also sandboxed). Never on the host.
"""
import difflib, hashlib, http.client, http.server, json, queue, re, secrets, shutil, subprocess, sys, threading, time
from pathlib import Path
import retention_sandbox as s
import retention_run_tests as r
import retention_tasks as t

OUT = s.ROOT / "results" / "muse-retention-v1"
PI = "/opt/homebrew/bin/pi"
PI_VERSION = "1.12.0"
CONTEXT, MAX_OUTPUT = 32768, 8192
MAX_CALLS = 200  # runaway guard only; there is no time cap
MIN_FREE_GIB = 8
KEY = json.loads((Path.home() / ".omlx/settings.json").read_text())["auth"]["api_key"]

RULES = """
You are working in an Elixir project (Phoenix LiveView, Ecto, PostgreSQL, Oban). Your tools are read, edit and write; you cannot run commands. The tests are run for you after you finish, and you get the output if they fail. Do not modify anything under test/ or config/, or mix.exs. Make the change in lib/ and, if needed, priv/.

Project files:
"""
CAREFUL = "\nBefore editing anything, read the modules this change depends on, follow their callers, and list the invariants and project conventions your change must preserve. Then implement.\n"
REPAIR = "The project's tests were run on your changes and failed. Fix the implementation. Test output (end):\n\n"


def write(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=1))
    tmp.replace(path)


def omlx(method, path):
    conn = http.client.HTTPConnection("127.0.0.1", 8000, timeout=120)
    try:
        conn.request(method, path, headers={"Authorization": "Bearer " + KEY})
        res = conn.getresponse()
        return res.status, res.read()
    finally:
        conn.close()


def unload_all():
    status, body = omlx("GET", "/v1/models/status")
    for m in json.loads(body)["models"]:
        if m["loaded"]:
            omlx("POST", "/v1/models/%s/unload" % m["id"])


class Relay(http.server.ThreadingHTTPServer):
    """Forwards Pi's requests to oMLX unchanged, holding the real key, and records each call."""

    def __init__(self, model, directory):
        super().__init__(("127.0.0.1", 0), Handler)
        self.model, self.directory, self.token, self.calls = model, directory, secrets.token_hex(24), []
        self.rejected = []
        threading.Thread(target=self.serve_forever, daemon=True).start()


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        srv = self.server
        if self.path != "/v1/chat/completions" or self.headers.get("Authorization") != "Bearer " + srv.token:
            return self.send_error(403)
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        data = json.loads(raw)
        tools = sorted(x["function"]["name"] for x in data.get("tools", []))
        if data["model"] != srv.model or not set(tools) <= {"read", "edit", "write"} or len(srv.calls) >= MAX_CALLS:
            srv.rejected.append(dict(model=data["model"], tools=tools, calls=len(srv.calls)))
            return self.send_error(400)
        if not srv.calls:
            write(srv.directory / "request-first.json", data)
        row = dict(n=len(srv.calls), tools=tools, messages=len(data["messages"]), reasoning_chars=0,
                   params={k: v for k, v in data.items() if k not in ("messages", "tools")}, start=time.time())
        srv.calls.append(row)
        conn = http.client.HTTPConnection("127.0.0.1", 8000, timeout=1800)
        began = time.monotonic()
        try:
            conn.request("POST", self.path, raw, {"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
            res = conn.getresponse()
            row["status"] = res.status
            self.send_response(res.status)
            self.send_header("Content-Type", res.getheader("Content-Type"))
            self.end_headers()
            if res.status != 200:
                body = res.read()
                row["error"] = body.decode(errors="replace")[:1000]
                self.wfile.write(body)
                return
            for line in res:
                self.wfile.write(line)
                if line.startswith(b"data: ") and not line.startswith(b"data: [DONE]"):
                    part = json.loads(line[6:])
                    if part.get("usage"):
                        row["usage"] = part["usage"]
                    if part.get("error"):
                        row["error"] = str(part["error"])[:1000]
                    for choice in part.get("choices", []):
                        delta = choice.get("delta", {})
                        row["reasoning_chars"] += len(delta.get("reasoning_content") or delta.get("reasoning") or "")
                        if choice.get("finish_reason"):
                            row["finish"] = choice["finish_reason"]
        except (BrokenPipeError, ConnectionResetError):
            row["client_gone"] = True
        finally:
            row["seconds"] = round(time.monotonic() - began, 2)
            conn.close()
            with (srv.directory / "calls.jsonl").open("a") as f:
                f.write(json.dumps(row) + "\n")
            u = row.get("usage") or {}
            r.log("  call", row["n"], srv.model, "%.0fs" % row["seconds"], "prompt", u.get("prompt_tokens"),
                  "out", u.get("completion_tokens"), row.get("finish") or row.get("error", "")[:120])


class Pi:
    def __init__(self, run, app, relay, model, effort, directory):
        agent = run / "agent"
        agent.mkdir()
        compat = dict(supportsDeveloperRole=False, supportsStore=False, maxTokensField="max_tokens",
                      thinkingFormat="chat-template", chatTemplateKwargs=dict(reasoning_effort={"$var": "thinking.effort"}))
        if model == "qwen4":
            compat["chatTemplateKwargs"]["enable_thinking"] = True
        provider = dict(api="openai-completions", apiKey=relay.token, baseUrl="http://127.0.0.1:%d/v1" % relay.server_port,
                        models=[dict(id=model, reasoning=True, contextWindow=CONTEXT, maxTokens=MAX_OUTPUT, compat=compat)])
        write(agent / "models.json", dict(providers=dict(localbench=provider)))
        write(agent / "settings.json", dict(compaction=dict(enabled=True, reserveTokens=9000, keepRecentTokens=8000),
                                            retry=dict(enabled=False)))
        argv = [PI, "--offline", "--no-mcp", "--mode", "rpc", "--no-extensions", "--no-skills", "--no-context-files",
                "--no-prompt-templates", "--no-themes", "--no-approve", "--tools", "read,edit,write",
                "--provider", "localbench", "--model", model, "--thinking", effort, "--session", run / "session.jsonl"]
        env = s.env(run, PI_CODING_AGENT_DIR=str(agent), PI_OFFLINE="1")
        self.run, self.events_path = run, directory / "events.jsonl"
        self.p = subprocess.Popen(s.command(run, argv, port=relay.server_port), env=env, cwd=app, text=True,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=(directory / "stderr.log").open("a"))
        self.lines = queue.Queue()
        threading.Thread(target=self.pump, daemon=True).start()

    def pump(self):
        for line in self.p.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def turn(self, message, deadline):
        """Returns (status, events). status: settled, timeout or died."""
        self.p.stdin.write(json.dumps(dict(type="prompt", message=message)) + "\n")
        self.p.stdin.flush()
        events = []
        while True:
            try:
                line = self.lines.get(timeout=max(0.01, deadline - time.monotonic()))
            except queue.Empty:
                return "timeout", events
            if line is None:
                return "died", events
            e = json.loads(line)
            if e["type"] not in ("message_update", "message_start", "turn_start", "tool_execution_update"):
                events.append(e)
                with self.events_path.open("a") as f:
                    f.write(line)
            if e["type"] == "response" and not e.get("success"):
                return "died", events
            if e["type"] == "agent_settled":
                return "settled", events

    def stop(self):
        self.p.terminate()
        try:
            self.p.wait(5)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()


class Infra(Exception):
    pass


def graded(run, task, app, hidden):
    """Pristine tree + the model's unprotected files. Protected edits are reported, never applied."""
    pristine = t.build(task, run / "pristine")
    before, after = t.digest(pristine), t.digest(app)
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    bad = [k for k in changed if t.protected(k) or after.get(k) == "special"]
    tree = t.build(task, run / "candidate", *(["hidden"] if hidden else []))
    diff = []
    for rel in changed:
        if rel in bad:
            continue
        old = (pristine / rel).read_text(errors="replace") if rel in before else ""
        new = (app / rel).read_text(errors="replace") if rel in after else ""
        diff += difflib.unified_diff(old.splitlines(True), new.splitlines(True), "a/" + rel, "b/" + rel)
        if rel in after:
            (tree / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(app / rel, tree / rel)
        else:
            (tree / rel).unlink()
    result = r.run_tree(tree)
    shutil.rmtree(tree)
    shutil.rmtree(pristine)
    if re.search(r"initdb: error|pg_ctl: could not|could not start server", result["output"]):
        raise Infra("PostgreSQL did not start in the sandbox")
    return result, changed, bad, "".join(diff)


def expected_tests(task, label):
    d = json.loads((OUT / "validation" / (task + ".json")).read_text())
    return d[label][0]["tests"]


def attempt_once(task, arm, model, effort, directory):
    unload_all()
    run = s.scratch()
    relay = pi = None
    try:
        app = t.build(task, run / "app")
        files = sorted(str(p.relative_to(app)) for p in app.rglob("*") if p.is_file())
        prompt = (t.TASKS / task / "prompt.md").read_text() + RULES + "\n".join(files) + "\n"
        if arm == "C":
            prompt += CAREFUL
        (directory / "prompt.txt").write_text(prompt)
        relay = Relay(model, directory)
        pi = Pi(run, app, relay, model, effort, directory)
        began = time.monotonic()
        deadline = began + 10**8  # no time cap (amendment 1)
        message, turns, events, test_seconds, status = prompt, [], [], 0.0, None
        for number in range(3):
            status, got = pi.turn(message, deadline)
            events += got
            if status == "died":
                raise Infra("Pi exited or refused the prompt: " + json.dumps(got[-1:])[:400])
            clock = time.monotonic()
            result, changed, bad, diff = graded(run, task, app, hidden=False)
            test_seconds += time.monotonic() - clock
            turns.append(dict(turn=number, status=status, visible_ok=result["ok"], tests=result["tests"],
                              failures=result["failures"], changed=changed, prohibited=bad))
            (directory / ("visible-%d.txt" % number)).write_text(result["output"])
            r.log(" ", task, arm, "turn", number, status, "visible", "PASS" if result["ok"] else "FAIL",
                  "(%s tests, %s failures)" % (result["tests"], result["failures"]))
            if status != "settled" or result["ok"] or bad or time.monotonic() >= deadline:
                break
            message = REPAIR + result["output"][-5000:]
        seconds = time.monotonic() - began
        pi.stop()
        if (run / "session.jsonl").exists():
            shutil.copyfile(run / "session.jsonl", directory / "session.jsonl")

        calls = relay.calls
        errors = [c for c in calls if c.get("status") != 200 or c.get("error")]
        overflow = any(re.search(r"context|too long|too many tokens", c.get("error", ""), re.I) for c in errors)
        if status != "timeout" and (any(x["calls"] < MAX_CALLS for x in relay.rejected) or (errors and not overflow) or not calls):
            raise Infra("inference fault: %s %s" % (relay.rejected, [c.get("error", c.get("status")) for c in errors][:3]))

        final, changed, bad, diff = graded(run, task, app, hidden=True)
        (directory / "final-tests.txt").write_text(final["output"])
        (directory / "patch.diff").write_text(diff)
        visible_ok = turns[-1]["visible_ok"]
        truncated = any(c.get("finish") == "length" for c in calls)
        complete = final["ok"] and final["tests"] == expected_tests(task, "reference")
        limited = bool(relay.rejected)
        passed = complete and not bad and status == "settled" and not truncated and not limited
        category = ("passed" if passed else "prohibited_change" if bad else "call_limit" if limited else "timeout" if status == "timeout"
                    else "truncated" if truncated else "overflow" if overflow else "no_change" if not changed
                    else "hidden_only_failure" if visible_ok else "visible_failure")
        usage = [c.get("usage") or {} for c in calls]
        tool_end = [e for e in events if e["type"] == "tool_execution_end"]
        total = lambda k: sum(u.get(k) or 0 for u in usage)
        return dict(
            task=task, arm=arm, model=model, effort=effort, passed=passed, category=category,
            hidden_suite_ok=complete, visible_ok=visible_ok, final_tests=final["tests"], final_failures=final["failures"],
            turns=turns, prohibited=bad, changed=changed, seconds=round(seconds, 1), test_seconds=round(test_seconds, 1),
            model_seconds=round(sum(c.get("seconds", 0) for c in calls), 1), first_call_seconds=calls[0].get("seconds") if calls else None,
            calls=len(calls), prompt_tokens=total("prompt_tokens"), output_tokens=total("completion_tokens"),
            cached_tokens=sum((u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0 for u in usage),
            max_prompt_tokens=max((u.get("prompt_tokens") or 0 for u in usage), default=0),
            finishes=sorted({c.get("finish") or "none" for c in calls}),
            reasoning_chars=sum(c["reasoning_chars"] for c in calls), tool_calls=len(tool_end),
            tool_errors=sum(bool(e.get("isError")) for e in tool_end),
            compactions=sum(e["type"] == "compaction_end" for e in events),
            params=calls[0]["params"] if calls else None, finished=time.strftime("%F %T"))
    finally:
        if pi:
            pi.stop()
        if relay:
            relay.shutdown()
            relay.server_close()
        shutil.rmtree(run, ignore_errors=True)


def attempt(task, arm, model, effort, group="attempts"):
    directory = OUT / group / task / arm
    done = directory / "result.json"
    if done.exists():
        return json.loads(done.read_text())
    for retry in range(3):
        if directory.exists():  # interrupted or faulty earlier try: keep it, start clean
            directory.rename(directory.with_name("%s-discarded-%d" % (arm, time.time_ns())))
        directory.mkdir(parents=True)
        free = shutil.disk_usage("/System/Volumes/Data").free / 2**30
        if free < MIN_FREE_GIB:
            sys.exit("STOP: only %.1f GiB free" % free)
        r.log("ATTEMPT", task, arm, model, effort, "(no time cap, %.0f GiB free)" % free)
        try:
            result = attempt_once(task, arm, model, effort, directory)
        except Infra as e:
            (directory / "infrastructure-fault.txt").write_text(str(e))
            r.log("INFRASTRUCTURE FAULT", task, arm, str(e)[:300])
            time.sleep(20)
            continue
        write(done, result)
        r.log("RESULT", task, arm, model, "PASS" if result["passed"] else "FAIL", result["category"],
              "%.0fs" % result["seconds"], "calls", result["calls"])
        return result
    sys.exit("STOP: repeated infrastructure faults on %s %s" % (task, arm))


def monitor():
    while True:
        with (OUT / "monitor.log").open("a") as f:
            f.write("%s free_gib=%.2f\n" % (time.strftime("%F %T"), shutil.disk_usage("/System/Volumes/Data").free / 2**30))
            f.flush()
            for cmd in (["memory_pressure", "-Q"], ["sysctl", "vm.swapusage"]):
                subprocess.run(cmd, stdout=f, stderr=f)
        time.sleep(30)


def fingerprint():
    files = sorted([*(s.ROOT / "scripts").glob("retention_*.py"), *(p for p in t.TASKS.rglob("*") if p.is_file()),
                    *(p for p in s.BUILD.rglob("*") if p.is_file() and not {"deps", "_build"} & set(p.relative_to(s.BUILD).parts))])
    files = [p for p in files if p.name != "retention_score.py"]
    return {str(p.relative_to(s.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def pilot():
    for arm, model, effort in [("muse-low", "muse", "low"), ("muse-high", "muse", "high"), ("qwen-high", "qwen4", "high")]:
        attempt(t.PILOT, arm, model, effort, "pilot")


def main():
    frozen = json.loads((OUT / "frozen.json").read_text())
    now = fingerprint()
    drift = sorted(k for k in set(now) | set(frozen["files"]) if now.get(k) != frozen["files"].get(k))
    if drift:
        sys.exit("STOP: files changed after the freeze: %s" % drift)
    muse = frozen["muse_effort"]
    first = {task: attempt(task, "A", "qwen4", "high") for task in t.SCORED}
    failed = [task for task in t.SCORED if not first[task]["passed"]]
    r.log("Qwen4 first pass complete:", len(t.SCORED) - len(failed), "of", len(t.SCORED), "passed; rescue phase for", failed)
    for i, task in enumerate(failed):
        qwen = [(task, "B", "qwen4", "high"), (task, "C", "qwen4", "high")]
        m = [(task, "M", "muse", muse)]
        for args in (qwen + m if i % 2 == 0 else m + qwen):
            attempt(*args)
    r.log("EXPERIMENT COMPLETE")


if __name__ == "__main__":
    assert subprocess.check_output([PI, "--version"], text=True).strip() == PI_VERSION, "Pi version changed"
    OUT.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=monitor, daemon=True).start()
    {"pilot": pilot, "main": main}[sys.argv[1]]()
