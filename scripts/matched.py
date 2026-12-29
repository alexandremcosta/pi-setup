"""Matched local-only effort and history controls. Run under caffeinate."""
import json, threading, time
from pathlib import Path
import baseline as x
from baseline import b

def original(label):
    return json.loads(next(Path("results/effort-v1/qwen4").glob(label+"-*.json")).read_text())

def call(model, effort, label, history, expected):
    template = {"reasoning_effort":effort}
    if model=="qwen4":
        template["enable_thinking"] = effort!="off"
    for attempt in range(3):
        try:
            return x.request(model+"_"+effort,model,label,history,expected,template=template,cap=2048)
        except (OSError,b.http.client.HTTPException,ValueError) as e:
            print(type(e).__name__,str(e)[:100])
            if attempt==2: raise
            time.sleep(10*(attempt+1))

def case(model,effort,label):
    r=original(label)
    return call(model,effort,label,r["request"]["messages"],r["expected"])

def live(effort):
    history=original("fixed0")["request"]["messages"][:1]
    for i in range(5):
        r=original("fixed"+str(i))
        history.append(r["request"]["messages"][-1])
        answer=call("qwen4",effort,"turn"+str(i),history,r["expected"])
        if not answer: break
        history.append(b.msg("assistant",answer))

def control(effort):
    for corrected in (False,True):
        r=original("live1")
        h=r["request"]["messages"]
        if corrected:
            a=h[2]["content"]
            assert a.count('"fast", "hold"')==1
            h[2]["content"]=a.replace('"fast", "hold"','"fast", "fast"')
        call("qwen4",effort,"corrected" if corrected else "wrong",h,r["expected"])

if __name__=="__main__":
    x.root=Path("results/matched-v1")
    x.root.mkdir(exist_ok=True)
    assert b.os.getenv("OMLX_PORT","8000")=="8000"
    b.key=b.key or json.loads((Path.home()/".omlx/settings.json").read_text())["auth"]["api_key"]
    ids=[m["id"] for m in b.api("models")["data"]]
    assert all(m in ids for m in x.models)
    threading.Thread(target=x.monitor,daemon=True).start()
    for effort in ("low","high"):
        live(effort)
    for effort in ("off","low","high"):
        control(effort)
    efforts=["low","medium","high"]
    for i,label in enumerate(["fixed0","fixed1","fixed2","fixed3","fixed4","replay","clean"]):
        for effort in efforts[i%3:]+efforts[:i%3]:
            case("muse",effort,label)
