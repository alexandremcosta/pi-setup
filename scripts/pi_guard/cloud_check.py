"""Cloud bridge boundary checks. Run from pi-setup with the installed pi-guard directory.
Starts one Claude task on a synthetic file and cancels it."""
import contextlib,json,os,subprocess as sp,sys,tempfile,time,http.client,shutil
from pathlib import Path
sys.dont_write_bytecode=True
E=Path(sys.argv[1]).resolve(); sys.path.insert(0,str(E))
import cloud,launch
H=Path.home(); repo=Path.cwd()
with tempfile.TemporaryDirectory(dir=repo,prefix='bridge-check-') as d, tempfile.TemporaryDirectory(dir='/private/tmp') as t, contextlib.ExitStack() as st:
    d=Path(d); root=Path(t); sp.run(['git','init','-q'],cwd=d,check=True)
    (d/'a.py').write_text('x=1\n'); (d/'.env').write_text('FAKE=1\n'); (d/'link').symlink_to(repo/'README.md')
    # 1. reviewer boundary: run plain commands under the generated codex profile
    n=root/'neutral'
    base=launch.safehouse(root,'pi')
    home=root/'h'; home.mkdir()
    (root/'p.sb').write_text(cloud.profile(base,d,home,1,''))
    for c in ['cat a.py','git status --short','cat .env','cat link',f'cat {H}/.codex/auth.json',f'ls {H}/Code','echo y > a.py','curl -sS -m5 https://example.com','curl -sS -m3 http://127.0.0.1:8000/']:
        r=sp.run(['/usr/bin/sandbox-exec','-f',root/'p.sb','/bin/sh','-c',c],cwd=d,capture_output=True,text=True,env=dict(PATH=launch.PATH,HOME=str(home),GIT_CONFIG_SYSTEM='/dev/null'))
        print('reviewer',c.replace(str(H),'~'),'->','ok' if not r.returncode else 'denied: '+r.stderr.strip()[-150:])
    # 2. git inside the Pi sandbox
    p=sp.Popen([E/'launch.py','--no-session','--mode','rpc'],cwd=d,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
    print(json.dumps(dict(type='bash',command='git status --short && git add a.py && git -c user.name=t -c user.email=t@t commit -qm x && echo committed; mv .git g; echo moved=$?')),file=p.stdin,flush=True)
    for line in p.stdout:
        e=json.loads(line)
        if e['type']=='response': print(e['data']['output']); break
    p.stdin.close(); p.wait(timeout=30)
    # 3. a disconnected caller stops the host process
    srv=cloud.start(st,d,lambda a:launch.safehouse(root,a),launch.PATH,launch.CA)
    count=lambda:sp.run(['pgrep','-f','claude --restricted --strict-mcp-config --no-session-persistence --permission-mode plan --tools Read,Glob,Grep -p$'],capture_output=True,text=True).stdout.split()
    c=http.client.HTTPConnection('127.0.0.1',srv.server_port)
    c.request('POST','/run',json.dumps(dict(kind='plan',value='Write a very long essay about a.py')),{'Authorization':'Bearer '+srv.token})
    time.sleep(4); print('running',len(count())); c.close(); time.sleep(4); print('after disconnect',len(count()))
    c=http.client.HTTPConnection('127.0.0.1',srv.server_port); c.request('POST','/run','{}',{'Authorization':'Bearer wrong'}); print('wrong token',c.getresponse().status)
# 4. closing the launcher stops a task that is still running
with tempfile.TemporaryDirectory(dir=repo,prefix='bridge-check-') as d, tempfile.TemporaryDirectory(dir='/private/tmp') as t:
    with contextlib.ExitStack() as st:
        srv=cloud.start(st,Path(d),lambda a:launch.safehouse(Path(t),a),launch.PATH,launch.CA)
        c=http.client.HTTPConnection('127.0.0.1',srv.server_port)
        c.request('POST','/run',json.dumps(dict(kind='plan',value='Write a very long essay')),{'Authorization':'Bearer '+srv.token})
        time.sleep(4); print('running',len(count()))
    print('after exit',len(count()))
print('leftover homes',list((H/'.local/share/pi-guard-cloud').iterdir()))
