"""Can the current oMLX settings serve a long prompt? One synthetic request per call. Changes no settings.

  python3 -B scripts/context_probe.py MODEL TARGET_TOKENS
"""
import json, random, subprocess, sys, threading, time, urllib.request, urllib.error
from pathlib import Path

root = Path(__file__).resolve().parent.parent
out = root / "results/context-probe-v1"
out.mkdir(parents=True, exist_ok=True)
key = json.loads((Path.home() / ".omlx/settings.json").read_text())["auth"]["api_key"]


def call(path, body=None, timeout=1800):
    req = urllib.request.Request("http://127.0.0.1:8000" + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or "{}")


def sh(*c):
    return subprocess.run(c, capture_output=True, text=True).stdout.strip()


model, target = sys.argv[1], int(sys.argv[2])
for m in call("/v1/models/status")["models"]:
    if m["loaded"]:
        call("/v1/models/%s/unload" % m["id"], {})
random.seed(target + len(model) + int(time.time()))
marker = "cedar_%d" % random.randrange(10**6)
lines, i = ["# The release marker is %s" % marker], 0
while i < target // 30:  # each line is roughly 30 tokens
    a, b = random.randrange(10**6), random.randrange(10**6)
    lines.append("def handle_%d(order_%d, attrs), do: Repo.update(Order.changeset(order_%d, %%{total: %d}))" % (a, b, b, i))
    i += 1
prompt = "\n".join(lines) + "\n\nWhat is the release marker stated in the first line? Reply with the marker only."
swap_before, samples, done = sh("sysctl", "-n", "vm.swapusage"), [], threading.Event()


def watch():
    while not done.wait(5):
        samples.append((sh("memory_pressure", "-Q").splitlines()[-1], sh("sysctl", "-n", "vm.swapusage")))


threading.Thread(target=watch, daemon=True).start()
body = dict(model=model, max_tokens=1024, messages=[dict(role="user", content=prompt)],
            chat_template_kwargs=dict(enable_thinking=False) if model == "qwen4" else dict(reasoning_effort="low"))
began = time.monotonic()
try:
    res = call("/v1/chat/completions", body)
    row = dict(ok=True, usage=res.get("usage"), finish=res["choices"][0].get("finish_reason"),
               answer=(res["choices"][0]["message"].get("content") or "")[-80:])
    row["found"] = marker in row["answer"]
except urllib.error.HTTPError as e:
    row = dict(ok=False, status=e.code, error=e.read().decode(errors="replace")[:600])
except Exception as e:
    row = dict(ok=False, error=repr(e)[:600])
done.set()
row.update(model=model, target=target, seconds=round(time.monotonic() - began, 1), swap_before=swap_before,
           swap_after=sh("sysctl", "-n", "vm.swapusage"), min_free=min((s[0] for s in samples), key=lambda x: int("".join(filter(str.isdigit, x)) or 0), default=None),
           free_disk=sh("df", "-h", "/System/Volumes/Data").splitlines()[-1].split()[3])
(out / ("%s-%d.json" % (model, target))).write_text(json.dumps(row, indent=1))
print(json.dumps(row))
