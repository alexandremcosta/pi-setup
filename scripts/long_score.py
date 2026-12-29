"""Audit actual Pi inputs, tool results and semantic answers without inference."""
import json, re
from pathlib import Path
from baseline import score
from long_cases import build

root=Path("results/pi-long-v1")

def read(p):
    return json.loads(p.read_text())

def audit(d):
    model,case=d.parent.name,d.name
    files,order,_,expected,_=build(case)
    assert read(d/'oracle.meta')==dict(expected=expected,order=order)
    print(model,case)
    for stage in order+['history','summary','compact','fresh']:
        paths=sorted(d.glob(stage+'-*.json'))
        if not paths or not (d/(stage+'.events')).exists():continue
        rows=[read(p) for p in paths]
        if any('seconds' not in r for r in rows):continue
        events=read(d/(stage+'.events'))
        for r in rows:
            assert r['status']==200 and r['finish'] in ('tool_calls','stop'),(stage,r.get('finish'))
            req=r['payload']
            assert req['model']==model
            assert req['chat_template_kwargs']==({'reasoning_effort':'high','enable_thinking':True} if model=='qwen4' else {'reasoning_effort':'low'})
            assert r['usage']['prompt_tokens']+req['max_tokens']<=32768
        reads=[e['args'].get('path') for e in events if e['type']=='tool_execution_start']
        errors=sum(bool(e.get('isError')) for e in events if e['type']=='tool_execution_end')
        usage=[r['usage'] for r in rows]
        print(stage,'prompt',','.join(str(u['prompt_tokens']) for u in usage),
              'cached',','.join(str(u['prompt_tokens_details']['cached_tokens']) for u in usage),
              'output',sum(u['completion_tokens'] for u in usage),
              'seconds',round(sum(r['seconds'] for r in rows),1),end=' ')
        if stage in files:
            tools=[m for m in rows[-1]['payload']['messages'] if m['role']=='tool']
            print('reads',reads,'errors',errors,'full',bool(tools and files[stage] in tools[-1]['content']))
        elif stage=='summary':print()
        else:
            last=[e for e in events if e['type']=='agent_end'][-1]['messages'][-1]
            text=''.join(c['text'] for c in last['content'] if c['type']=='text')
            clean=re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$','',text.strip(),flags=re.I)
            checks=score(clean,expected) or {'invalid':False}
            print('reads',reads,'strict',all((score(text,expected) or {'invalid':False}).values()),'failed',[k for k,v in checks.items() if not v])
            if not all(checks.values()):print('answer',repr(text[:600]))

if __name__=='__main__':
    for p in sorted(root.glob('*/*/oracle.meta')):audit(p.parent)
