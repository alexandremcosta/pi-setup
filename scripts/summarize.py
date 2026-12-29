import json, pathlib, baseline as b
print("run model stage prompt cached generated reasoning finish seconds strict tolerant")
for f in sorted(pathlib.Path("results").glob("*/*/*.json")):
 if f.parts[1].startswith("pi-"): continue
 r=json.loads(f.read_text())
 d=r["response"]
 c=d["choices"][0]
 u=d["usage"]
 a=c["message"].get("content") or ""
 e=r["expected"]
 print(f.parent.parent.name,f.parent.name,f.stem.split("-")[0],u["prompt_tokens"],u.get("prompt_tokens_details",{}).get("cached_tokens"),u["completion_tokens"],u.get("completion_tokens_details",{}).get("reasoning_tokens"),c["finish_reason"],round(r["seconds"],1),all((b.score(a,e) or {"invalid":False}).values()),sum((b.b.grade(a,e) or {}).values()),"MISMATCH" if r["count"]!=u["prompt_tokens"] else "")
