"""Run with caffeinate -i python3 -u baseline.py. Synthetic data only."""
import json, time, hashlib, subprocess, threading, os, sys
from pathlib import Path
import context_bench as b

root = Path("results/baseline-v1")
models = {"qwen4":"Qwen4-35B-A3B-oQ3h-mtp",
          "muse":"Muse-Glimmer-1.5-30B-QAD-INT4-MLX-4bit"}

def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)

def score(answer, expected):
    try:
        obj = json.loads(answer, object_pairs_hook=unique)
    except ValueError:
        return None
    if not isinstance(obj, dict):
        return None
    return {k:json.dumps(obj.get(k),sort_keys=True) == json.dumps(v,sort_keys=True) for k,v in expected.items()} | {"exact_keys":obj.keys()==expected.keys()}

def monitor():
    with (root/"memory.log").open("a") as f:
        while True:
            print(time.time(), file=f, flush=True)
            for cmd in [["memory_pressure","-Q"],["sysctl","vm.swapusage"],["vm_stat"]]:
                subprocess.run(cmd, stdout=f, stderr=f)
            time.sleep(15)

def request(alias, model, name, history, expected, *, template=None, cap=None):
    payload = dict(model=model,messages=history,chat_template_kwargs={"enable_thinking":False})
    effort = os.getenv("BENCH_EFFORT")
    if effort:
        payload["chat_template_kwargs"] = {"reasoning_effort":effort}
    budget = 1536 if effort else 512
    if template is not None:
        payload["chat_template_kwargs"] = template
    budget = cap or budget
    body = dict(payload,temperature=0,max_tokens=budget,stream=False)
    digest = hashlib.sha256(json.dumps(body).encode()).hexdigest()
    path = root/alias/(name+"-"+digest[:12]+".json")
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        row = json.loads(path.read_text())
    else:
        print(alias,name,"preflight")
        t = time.monotonic()
        info = b.api("tokenize",payload)
        n, limit = info["count"], info["max_model_len"]
        if not 0 < n <= min(limit,32768)-budget:
            print("Skipped for context budget",n,limit)
            return None
        start = time.monotonic()
        print(alias,name,n,"tokens")
        data = b.api("chat/completions",body)
        row = dict(request=body,response=data,expected=expected,count=n,limit=limit,
                   preflight_s=start-t,seconds=time.monotonic()-start,epoch=time.time())
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(row,indent=2))
        tmp.replace(path)
    data = row["response"]
    choice = data["choices"][0]
    message = choice["message"]
    answer = message.get("content") or ""
    checks = score(answer,expected)
    valid = (choice["finish_reason"]=="stop" and data["usage"]["prompt_tokens"]==row["count"]
             and (template is not None or effort=="low" or not any(message.get(k) for k in ("reasoning","reasoning_content"))) and "<think>" not in answer)
    print(alias,name,round(row["seconds"],2),data["usage"],choice["finish_reason"],
          checks,"eligible" if valid else "inspect")
    return answer if valid and answer else None

def run(alias, model):
    system = b.msg("system","Follow the latest user requirements. Return only the requested JSON.")
    state = dict(queue="cedar_47",attempts=6,unique=413,audit="amber_26",limit=80,mult=7,cap=97,inclusive=False)
    fixed, live = [system], [system]
    prev = 0
    for i,end in enumerate([0,100,205,410,740]):
        update,delta = b.updates[i]
        state.update(delta)
        question,expected = b.task(state)
        content = b.base if not i else "Unrelated regression fixtures:\n"+b.fixture(prev,end)+"\n"+update
        prev = end
        user = b.msg("user",content+"\n"+question)
        fixed.append(user)
        answer = request(alias,model,"fixed"+str(i),fixed,expected)
        if live is not None:
            live.append(user)
            if live != fixed:
                answer = request(alias,model,"live"+str(i),live,expected)
            if answer is None:
                live = None
            else:
                live.append(b.msg("assistant",answer))
        fixed.append(b.msg("assistant",json.dumps(expected)))
    replay = b.base+"\n"+"\n".join(u for u,_ in b.updates)
    clean = """Export queue cedar_47. Max attempts 4. Unique for 307 seconds. Audit tag amber_26.
route(plan,size) returns hold at or above 95, otherwise fast for pro, otherwise slow.
Retry delay in seconds is min(79, 11 * attempt)."""
    for label,text in [("replay",replay),("clean",clean)]:
        request(alias,model,label,[system,b.msg("user",text+"\n"+question)],expected)

if __name__=="__main__":
    if "--effort-test" in sys.argv:
        root = Path("results/effort-v1")
        models = dict(reversed(list(models.items())))
    else:
        os.environ.pop("BENCH_EFFORT",None)
    root.mkdir(parents=True,exist_ok=True)
    threading.Thread(target=monitor,daemon=True).start()
    if not b.key and os.environ.get("USE_LOCAL_OMLX_KEY")=="1" and os.getenv("OMLX_PORT","8000")=="8000":
        b.key = json.loads((Path.home()/".omlx/settings.json").read_text())["auth"]["api_key"]
    ids = [x["id"] for x in b.api("models")["data"]]
    print(ids)
    for alias,full in models.items():
        matches = [x for x in ids if x.split("/")[-1].lower() in (full.lower(),alias)]
        if full in matches:
            matches = [full]
        if len(matches)!=1:
            sys.exit("Ambiguous or absent model "+alias)
        if "--effort-test" in sys.argv:
            os.environ["BENCH_EFFORT"] = "low" if alias=="muse" else "off"
        run(alias,matches[0])
