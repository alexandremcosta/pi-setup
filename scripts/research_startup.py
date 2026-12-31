"""Inspect Claude's initialization response without sending user turns."""
import json, subprocess as sp, tempfile, sys
from pathlib import Path

base = "WebSearch,WebFetch,Workflow,Agent"
for mode in sys.argv[1:]:
    out = Path("results/research-startup-v1",mode)
    out.mkdir(parents=True)
    args = ["claude","-p","--verbose","--input-format","stream-json","--output-format","stream-json","--no-session-persistence","--strict-mcp-config"]
    args += ["--setting-sources",""] if "plain" in mode else ["--restricted"]
    if "default" not in mode:
        args += ["--tools",base+(",Skill" if "skill" in mode else ""), "--allowedTools",base]
    if "enable" in mode and "optin" not in mode:
        args[1:1]=["--settings",'{"disableWorkflows":false}']
    if "optin" in mode:
        args[1:1]=["--settings",'{"enableWorkflows":true}']
    req = dict(type="control_request",request_id="init",request=dict(subtype="initialize"))
    with tempfile.TemporaryDirectory(dir="/private/tmp") as cwd:
        p=sp.run(args,input=json.dumps(req)+"\n",text=True,capture_output=True,cwd=cwd,timeout=25)
    result=dict(args=args,status=p.returncode)
    for line in p.stdout.splitlines():
        e=json.loads(line)
        if e["type"]=="control_response":
            r=e["response"].get("response",{})
            result.update(keys=list(r),count=len(r.get("commands",[])),matches=[x["name"] for x in r.get("commands",[]) if "workflow" in x["name"] or "research" in x["name"]])
    (out/"init.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result if "keys" in result else (result,p.stderr[:300]))
