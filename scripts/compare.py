"""Aggregate scored requests, keeping live and control histories separate."""
from pathlib import Path
import json, re
from baseline import score
from collections import defaultdict

groups=defaultdict(list)
for f in sorted(Path("results").glob("*-v1/*/*.json")):
    if f.parts[1] not in ("matched-v1","phoenix-v1"): continue
    r=json.loads(f.read_text())
    d=r["response"]
    u=d["usage"]
    c=d["choices"][0]
    assert r["count"]==u["prompt_tokens"]
    a=c["message"].get("content") or ""
    clean=re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$','',a.strip(),flags=re.I)
    def passed(text):
        checks=score(text,r["expected"])
        return int(c["finish_reason"]=="stop" and bool(checks) and all(checks.values()))
    kind="control" if f.name.startswith(("wrong","corrected")) else "main"
    groups[f.parts[1],f.parts[2],kind].append((1,passed(a),passed(clean),int(c["finish_reason"]=="length"),u["completion_tokens"],u["completion_tokens_details"]["reasoning_tokens"],u["prompt_tokens_details"]["cached_tokens"],r["seconds"]))
    if not passed(clean):
        print(f.parent.name,f.stem.split("-")[0],[k for k,v in (score(clean,r["expected"]) or {"invalid":False}).items() if not v])
print("run model group n strict tolerant length output reasoning cached seconds")
for key,rows in groups.items():
    print(*key,*(round(sum(col),1) for col in zip(*rows)))
