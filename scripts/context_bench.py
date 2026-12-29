"""Offline synthetic Elixir context test. Only calls loopback. No model output is executed."""
import os, sys, json, time, random, re, getpass, http.client
from pathlib import Path
from datetime import datetime

key = os.getenv("OMLX_API_KEY", "")
def api(path, data=None):
    global key
    for attempt in range(2):
        conn = http.client.HTTPConnection("127.0.0.1", int(os.getenv("OMLX_PORT","8000")), timeout=2400)
        headers = {"Content-Type":"application/json"}
        if key:
            headers["Authorization"] = "Bearer " + key
        try:
            conn.request("GET" if data is None else "POST", "/v1/"+path,
                         None if data is None else json.dumps(data), headers)
            res = conn.getresponse()
            raw = res.read().decode()
            if res.status in (401,403) and not attempt and sys.stdin.isatty():
                key = getpass.getpass("Local oMLX API key (hidden): ")
                continue
            if res.status != 200:
                raise ValueError("HTTP %s %s" % (res.status,raw[:450]))
            return json.loads(raw)
        finally:
            conn.close()

def select(ids, label, name, alias):
    for wanted in (os.getenv(label+"_MODEL"),name,alias):
        if not wanted: continue
        for mid in ids:
            if mid.split("/")[-1].lower()==wanted.lower(): return mid
    print("Select",label,"by number. Choose the main model, never the drafter.")
    for i,mid in enumerate(ids,1): print(i,mid)
    n=int(input("Number: "))
    if not 1<=n<=len(ids): raise ValueError("Invalid model number")
    return ids[n-1]

def msg(role,content): return dict(role=role,content=content)
def fixture(start,end):
    rng=random.Random(117+start)
    return "\n".join('  test "case %d", do: assert %s.route(:%s, %d) == {:%s, %d}' %
        (i,rng.choice(["Refund","Invoice","Notify","Sync"]),rng.choice(["basic","pro","team"]),
         rng.randrange(100),rng.choice(["fast","slow","hold"]),rng.randrange(100)) for i in range(start,end))

base = """Implement the Export worker in an Elixir app. Only my explicit Export changes supersede earlier requirements. Other workers' fixtures are irrelevant.
Export queue is cedar_47. Max attempts 6. Unique for 413 seconds. Audit tag amber_26.
route(plan, size) returns hold for size above 80, otherwise fast for pro, otherwise slow.
Retry delay in seconds is min(97, 7 * attempt)."""
updates = [
 ("",{}),
 ("Export change: queue is now tide_82. Raise size threshold to 95.",dict(queue="tide_82",limit=95)),
 ("Export change: retry multiplier is 11. Set unique period to 307 seconds.",dict(mult=11,unique=307)),
 ("Export change: hold at or above the current threshold. Max attempts now 4.",dict(inclusive=True,attempts=4)),
 ("Export change: revert queue to its original value. Retry cap now 79.",dict(queue="cedar_47",cap=79))]
def task(state):
    n=state["limit"]
    cases=[("pro",79),("pro",80),("basic",81),("pro",94),("pro",95),("basic",95),("pro",96),("basic",50)]
    expected={k:state[k] for k in ("queue","attempts","unique","audit")}
    expected["routes"]=["hold" if size>n or (size==n and state["inclusive"]) else
                        "fast" if plan=="pro" else "slow" for plan,size in cases]
    expected["delays"]=[min(state["cap"],state["mult"]*a) for a in (1,3,8,13)]
    return ("Return the current Export configuration and pure function results as JSON only. "
            "Keys: queue (string), attempts (max), unique (seconds), audit (tag string), "
            "routes (list of strings without colons for these plan,size pairs in order: %s), "
            "delays (list of retry seconds for attempts 1,3,8,13 even beyond max). "
            "Use integers for numbers. No explanation." % json.dumps(cases)),expected

def grade(answer,expected):
    try:
        obj=json.loads(re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$', '',answer.strip(),flags=re.I))
        if not isinstance(obj,dict): return None
    except ValueError: return None
    return {k:type(obj.get(k))==type(v) and obj[k]==v for k,v in expected.items()}

def run(model,rows,out):
    state=dict(queue="cedar_47",attempts=6,unique=413,audit="amber_26",limit=80,
               mult=7,cap=97,inclusive=False)
    history=[msg("system","Follow the latest user requirements. Return only the requested JSON.")]
    prev=0
    for i,(label,end) in enumerate(zip(["short","A","B","C","D","compact"],[0,210,440,890,1520,0])):
        if label=="compact":
            history=history[:1]
            content=base+"\n"+"\n".join(u for u,_ in updates)
        else:
            update,delta=updates[i]
            state.update(delta)
            content=base if not i else "Unrelated regression fixtures:\n"+fixture(prev,end)+"\n"+update
            prev=end
        question,expected=task(state)
        history.append(msg("user",content+"\n"+question))
        print(model,label,"running...",flush=True)
        start=time.monotonic()
        try:
            data=api("chat/completions",dict(model=model,messages=history,temperature=0,
                     max_tokens=1024,stream=False,chat_template_kwargs={"enable_thinking":False}))
            choice=data["choices"][0]
            answer=choice["message"].get("content") or ""
            scores=grade(answer,expected)
            row=dict(model=model,stage=label,seconds=round(time.monotonic()-start,2),
                     usage=data.get("usage"),finish=choice.get("finish_reason"),
                     expected=expected,answer=answer,checks=scores)
            print(label,(data.get("usage") or {}).get("prompt_tokens","?"),"prompt tokens,",
                  "invalid JSON" if scores is None else str(sum(scores.values()))+"/6",
                  row["seconds"],"s",flush=True)
            history.append(msg("assistant",answer or "[no answer]"))
        except (ValueError,OSError,http.client.HTTPException,KeyError,IndexError) as e:
            print("Request failed:",e)
            row=dict(model=model,stage=label,error=str(e))
        rows.append(row)
        out.write_text(json.dumps(rows,indent=2))
        if "error" in row and label!="compact":
            if not i: break
            break
    if "error" in row and 0<i<5:
        print("Long session stopped early. Compare only completed stages.")

def main():
    ids=[x["id"] for x in api("models")["data"]]
    models=[select(ids,"QWEN","Qwen4-35B-A3B-oQ3h-mtp","qwen4"),
            select(ids,"MUSE","Muse-Glimmer-1.5-30B-QAD-INT4-MLX-4bit","muse")]
    if len(set(models))!=2: raise ValueError("Choose different models")
    out=Path.cwd()/datetime.now().strftime("context-results-%Y%m%d-%H%M%S.json")
    print("Saving after each response to",out)
    rows=[]
    for model in models: run(model,rows,out)
    print("Results:",out)
if __name__=="__main__":
    try: main()
    except (OSError,ValueError,http.client.HTTPException) as e:
        sys.exit("Check local oMLX server, port and API access. "+str(e))
