"""Recompute Pi results from completed tool events and captured requests."""
import json,re
from pathlib import Path
from baseline import score
from phoenix_probe import expected

root=Path("results/pi-1.12.0")
for model in ("qwen4","muse"):
    d=root/model
    for stage in ("original","revision","archive","history","summary","compact","fresh"):
        events=d/(stage+".events")
        if not events.exists():continue
        ev=json.loads(events.read_text())
        rows=[json.loads(p.read_text()) for p in sorted(d.glob(stage+"-*.json"))]
        if not rows or not all("seconds" in r for r in rows):continue
        for r in rows:
            assert r["status"]==200 and r["finish"] in ("stop","tool_calls")
            assert r["payload"]["model"]==model
            assert r["payload"]["chat_template_kwargs"]["reasoning_effort"]==("high" if model=="qwen4" else "low")
        reads=[e["args"].get("path") for e in ev if e["type"]=="tool_execution_start"]
        errors=sum(bool(e.get("isError")) for e in ev if e["type"]=="tool_execution_end")
        usage=[r["usage"] for r in rows]
        print(model,stage,"inputs",[u["prompt_tokens"] for u in usage],"output",sum(u["completion_tokens"] for u in usage),"seconds",round(sum(r["seconds"] for r in rows),1),"reads",reads,"errors",errors,end=" ")
        if stage in ("history","compact","fresh"):
            last=[e for e in ev if e["type"]=="agent_end"][-1]["messages"][-1]
            text="".join(c["text"] for c in last["content"] if c["type"]=="text")
            clean=re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$","",text.strip(),flags=re.I)
            checks=score(clean,expected) or {"invalid":False}
            print("strict",all((score(text,expected) or {"invalid":False}).values()),"failed",[k for k,v in checks.items() if not v])
        else:print()
