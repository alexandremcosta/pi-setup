"""Read-only Pi RPC experiment. No user Pi state or generated programs are loaded."""
import http.client, http.server, json, os, shutil, subprocess, tempfile, threading, time, secrets, sys
from pathlib import Path
import phoenix_probe as f
import baseline as b

extended='--long' in sys.argv
root=Path('results/pi-long-v1' if extended else 'results/pi-1.12.0').resolve()
root.mkdir(exist_ok=True)
b.root=root
key=json.loads((Path.home()/'.omlx/settings.json').read_text())['auth']['api_key']
token=secrets.token_hex(24)
def write(path,value):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value,indent=2))
    tmp.replace(path)

class Relay(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_POST(self):
        if self.path!='/v1/chat/completions' or self.headers.get('Authorization')!='Bearer '+token:
            return self.send_error(403)
        raw=self.rfile.read(int(self.headers['Content-Length']))
        data=json.loads(raw)
        if data['model']!=model or any(t['function']['name']!='read' for t in data.get('tools',[])):
            return self.send_error(400)
        run=stage
        count=len(list(directory.glob(run+'-*.json')))
        if count>=12: return self.send_error(429)
        dest=directory/(run+'-%02d.json'%count)
        row=dict(payload=data,stage=run)
        write(dest,row)
        print(model,run,count,data.get('chat_template_kwargs'),data.get('max_tokens'),flush=True)
        conn=http.client.HTTPConnection('127.0.0.1',8000,timeout=900)
        start=time.monotonic()
        try:
            conn.request('POST',self.path,raw,{'Content-Type':'application/json','Authorization':'Bearer '+key})
            res=conn.getresponse()
            self.send_response(res.status)
            self.send_header('Content-Type',res.getheader('Content-Type'))
            self.end_headers()
            row['status']=res.status
            for line in res:
                self.wfile.write(line)
                if line.startswith(b'data: ') and not line.startswith(b'data: [DONE]'):
                    part=json.loads(line[6:])
                    if part.get('usage'): row['usage']=part['usage']
                    for choice in part.get('choices',[]):
                        if choice.get('finish_reason'):row['finish']=choice['finish_reason']
            print('done',run,row.get('finish'),(row.get('usage') or {}).get('prompt_tokens'))
        finally:
            row['seconds']=time.monotonic()-start
            write(dest,row)
            conn.close()

def rpc(p,kind,**fields):
    p.stdin.write(json.dumps(dict(type=kind,**fields))+'\n')
    p.stdin.flush()
    start=time.monotonic()
    events=[]
    for line in p.stdout:
        e=json.loads(line)
        if e['type'] in ('response','tool_execution_start','tool_execution_end','message_end','agent_end'):
            events.append(e)
            write(directory/(stage+'.events'),events)
        if e['type']=='response' and e.get('command')==kind:
            if not e['success']: raise RuntimeError(e.get('error','RPC error')[:300])
            if kind=='compact': return
        if e['type']=='agent_end':
            msgs=[m for m in e['messages'] if m['role']=='assistant']
            last=msgs[-1]
            if last.get('stopReason') in ('error','aborted','length'):
                raise RuntimeError(str(last.get('errorMessage',last.get('stopReason')))[:300])
            text=''.join(c['text'] for c in last['content'] if c['type']=='text')
            print(stage,'elapsed',round(time.monotonic()-start,1),'tools',sum(v['type']=='tool_execution_start' for v in events),'answer',repr(text[:60]))
            return
    raise RuntimeError('Pi exited early')

def experiment(home):
    global stage
    project=home/'fixture'
    project.mkdir()
    agent=home/'agent'
    agent.mkdir()
    compat=dict(supportsDeveloperRole=False,supportsStore=False,maxTokensField="max_tokens",thinkingFormat="chat-template",
                chatTemplateKwargs=dict(reasoning_effort={"$var":"thinking.effort"}))
    if model=='qwen4':compat['chatTemplateKwargs']['enable_thinking']=True
    provider=dict(api='openai-completions',apiKey=token,baseUrl='http://127.0.0.1:%s/v1'%server.server_port,
                  models=[dict(id=model,reasoning=True,contextWindow=32768,maxTokens=4096,compat=compat)])
    write(agent/'models.json',dict(providers=dict(localbench=provider)))
    write(agent/'settings.json',dict(compaction=dict(enabled=True,reserveTokens=4096,keepRecentTokens=1800 if extended else 350),retry=dict(enabled=False)))
    if extended:
        from long_cases import build
        files,order,question,expected,handoff=build(case)
        write(directory/'oracle.meta',dict(expected=expected,order=order))
        turns=[]
        for name in order:
            (project/(name+'.txt')).write_text(files[name])
            prompt=('This CI log is obsolete. Acknowledge in one sentence.' if name.startswith('log')
                    else 'Record these requirements for later. Briefly acknowledge only this file in one sentence.')
            turns.append((name,name,prompt))
    else:
        question=f.question
        handoff=f.spec+f.change
        turns=[('original','report','Summarize the initial constraints.'),('revision','revision','This supersedes earlier requirements. Summarize the changes.'),('archive','archive','This output is obsolete. Confirm that it is obsolete in one sentence without repeating the requirements.')]
        (project/'report.txt').write_text(f.spec)
        (project/'revision.txt').write_text(f.change)
        (project/'archive.txt').write_text(f.stale+b.b.fixture(0,155)+'\n'+f.stale)
    env=dict(HOME=str(home),PATH='/opt/homebrew/bin:/usr/bin:/bin',PI_CODING_AGENT_DIR=str(agent),PI_OFFLINE='1',LANG='en_US.UTF-8')
    def launch(path):
        return subprocess.Popen(['pi','--offline','--no-mcp','--mode','rpc','--no-extensions','--no-skills','--no-context-files','--no-prompt-templates','--tools','read','--provider','localbench','--model',model,'--thinking',effort,'--session',str(path)],
            env=env,cwd=project,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=open(directory/'stderr.log','a'),text=True)
    def stop(p):
        p.terminate()
        try:p.wait(5)
        except subprocess.TimeoutExpired:p.kill();p.wait()
    seed=directory/'seed.jsonl'
    if not (directory/'ready').exists():
        if seed.exists() and not extended:seed.rename(directory/('incomplete'+str(time.time_ns())+'.jsonl'))
        p=launch(seed)
        try:
            for stage,name,prompt in turns:
                checkpoint=directory/(stage+'.read')
                if extended and checkpoint.exists():continue
                rpc(p,'prompt',message='Read '+name+'.txt using the read tool. '+prompt)
                ev=json.loads((directory/(stage+'.events')).read_text())
                assert any(e['type']=='tool_execution_end' and not e.get('isError') for e in ev),stage
                if extended:checkpoint.touch()
        finally:stop(p)
        assert seed.stat().st_size>0
        (directory/'ready').touch()
    for branch in ['history','compact','fresh']:
        if (directory/(branch+'.done')).exists():continue
        path=home/(branch+'.jsonl')
        if branch!='fresh':shutil.copyfile(seed,path)
        p=launch(path)
        try:
            if branch=='compact':
                stage='summary'
                rpc(p,'compact')
            stage=branch
            prefix='Verified handoff:\n'+handoff if branch=='fresh' else ''
            rpc(p,'prompt',message=prefix+'\nUse the current requirements from this conversation. No further reads. Return bare JSON only.\n'+question)
            shutil.copyfile(path,directory/(branch+'.jsonl'))
            (directory/(branch+'.done')).touch()
        finally:stop(p)

if __name__=='__main__':
    if subprocess.check_output(["pi","--version"],text=True).strip()!="1.12.0":
        raise RuntimeError("Use a new results directory for a different Pi version")
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Relay)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    threading.Thread(target=b.monitor,daemon=True).start()
    for model,effort in [('qwen4','high'),('muse','low')]:
        for case in (['orders','refunds'] if extended else ['short']):
            directory=root/model/case if extended else root/model
            directory.mkdir(parents=True,exist_ok=True)
            print('Starting',model,case)
            with tempfile.TemporaryDirectory() as tmp:experiment(Path(tmp))
