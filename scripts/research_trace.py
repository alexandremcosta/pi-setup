"""Public-only probe. Record tool metadata and final text, never auth/session data."""
import json, subprocess as sp, tempfile, sys, time
from pathlib import Path
out = Path("results/research-trace-v1",sys.argv[1])
out.mkdir(parents=True)
tools="WebSearch,WebFetch,Workflow,Agent"
if "optin" not in sys.argv[1]:
    tools+=",Skill"
prompt="/deep-research Does Elixir Enum.take/2 support negative counts? Compare current and 1.14 HexDocs. Link both. If the native workflow is unavailable, stop without using any other method."
args=["claude","--restricted","--strict-mcp-config","--no-session-persistence","--tools",tools,"--allowedTools","WebSearch,WebFetch,Workflow,Agent","--verbose","--output-format","stream-json","-p",prompt]
mode=sys.argv[1]
if "split" in mode:
    args[args.index(tools):args.index(tools)+1]=tools.split(",")
if "plain" in mode:
    args[1:2]=["--setting-sources",""]
if "opus" in mode:
    args[1:1]=["--model","opus"]
if "enable" in mode:
    args[1:1]=["--settings",'{"enableWorkflows":true}']
(out/"args.json").write_text(json.dumps(args,indent=2))
start=time.monotonic()
with tempfile.TemporaryDirectory(dir="/private/tmp") as cwd, (out/"events.jsonl").open("w") as f:
    p=sp.Popen(args,cwd=cwd,stdin=sp.DEVNULL,stdout=sp.PIPE,text=True)
    for line in p.stdout:
        e=json.loads(line)
        row={k:e[k] for k in ("type","subtype","model","tools","is_error","duration_ms","total_cost_usd","num_turns","stop_reason") if k in e}
        if "slash_commands" in e:
            row["commands"]=[x for x in e["slash_commands"] if "research" in x or "workflow" in x]
        for c in e.get("message",{}).get("content",[]):
            if isinstance(c,dict) and c.get("type") in ("tool_use","tool_result"):
                row.setdefault("calls",[]).append({k:c[k] for k in ("type","name","is_error") if k in c})
        if e["type"]=="result":
            (out/"report.md").write_text(e.get("result",""))
            row["denials"]=[x["tool_name"] for x in e.get("permission_denials",[])]
        print(json.dumps(row),file=f,flush=True)
    print(p.wait(),time.monotonic()-start)
