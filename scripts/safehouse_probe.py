"""Run from repo root with a checksum-verified Safehouse v0.14.0 script path."""
import hashlib, os, socket, subprocess, sys, tempfile
from pathlib import Path

script = Path(sys.argv[1]).resolve()
assert hashlib.sha256(script.read_bytes()).hexdigest() == '523df1f541b880c09a5464d01462f120516a593165528ded839f7dcfeee913c9'
path = '/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'
with tempfile.TemporaryDirectory(dir='/private/tmp') as tmp:
    root = Path(tmp)
    home, project, state = [root / n for n in ('home','project','state')]
    for d in [home,project,state]:
        d.mkdir()
    files = ['../sibling','../home/.pi/agent.backup/canary','../home/.mix/canary','../home/.hex/canary']
    for name in files:
        p = project/name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('fake')
    (project/'link').symlink_to('../sibling')
    (project/'probe.cjs').write_text("""
const fs=require('fs'), net=require('net'), cp=require('child_process');
for(const file of ['local', 'link', ...process.argv.slice(4)]) {
  if(file==='local')fs.writeFileSync(file,'fake');
  try{fs.readFileSync(file);console.log(file,'readable')}catch(e){console.log(file,e.code)}
}
try{fs.appendFileSync("../sibling","test");console.log("outside writable")}catch(e){console.log("outside write",e.code)}
console.log('nested read exit',cp.spawnSync('/bin/cat',['link']).status)
for(const [label,target] of Object.entries({
  ipv4:{host:'127.0.0.1',port:+process.argv[2]},
  mapped:{host:'::ffff:127.0.0.1',port:+process.argv[2]},
  ipv6:{host:'::1',port:+process.argv[3]},
  socket:{path:process.cwd()+'/listener'},
  oMLX:{host:'127.0.0.1',port:8000}
})){
 const s=net.connect(target);
 s.setTimeout(2500,()=>s.destroy(new Error('timeout')));
 s.on('connect',()=>{console.log(label,'connected');s.destroy()});
 s.on('error',e=>console.log(label,e.code||e.message));
}
const server=net.createServer();
server.on('error',e=>console.log('bind',e.code));
server.listen(0,'127.0.0.1',()=>{console.log('ephemeral bind ok'); server.close()});
""")
    (project/'check.ts').write_text("""
import fs from 'node:fs';
export default function() {
 let result = 'readable';
 try { fs.readFileSync('link') } catch(e) { result=e.code }
 fs.writeFileSync('extension-result',result);
}
""")
    listeners=[]
    for family,addr in [(socket.AF_INET,('127.0.0.1',0)),(socket.AF_INET6,('::1',0)),(socket.AF_UNIX,str(project/'listener'))]:
        s=socket.socket(family)
        s.bind(addr)
        s.listen()
        listeners.append(s)
    ports=[str(s.getsockname()[1]) for s in listeners[:2]]
    env=dict(PATH=path,HOME=str(home))
    base=subprocess.check_output(['/bin/bash',script,'--workdir',project,'--stdout','--','pi'],env=env,text=True)
    assert f'(define HOME_DIR "{home}")' in base and '(home-subpath "/.pi")' in base
    env.update(HOME=str(state),TMPDIR=str(state),PI_CODING_AGENT_DIR=str(state/'agent'))
    extra=f'''
(deny file-read* file-write* (subpath "/Users") (subpath "/private/tmp")
 (subpath "/private/var/folders") (subpath "/opt/homebrew/var") (subpath "/Volumes"))
(allow file-read* file-write* (subpath "{project}") (subpath "{state}"))
(deny network-outbound (remote ip "localhost:*") (remote unix-socket))
(allow network-outbound (remote ip "localhost:8000"))
(allow network-outbound (literal "/private/var/run/mDNSResponder"))
'''
    for mode,rules in [('baseline',''),('restricted',extra)]:
        print(mode,rules,flush=True)
        profile=root/'policy.sb'
        profile.write_text(base+rules)
        for cmd in [['node','probe.cjs',*ports,*files],['pi','--version'],
                    ['pi','--offline','--no-session','--no-mcp','--no-tools','-nc','-ns','-np','--mode','rpc','-e','./check.ts'],['curl','-sS','--max-time','6','-o','/dev/null','-w','HTTPS %{http_code}\\n','https://hexdocs.pm/']]:
            print(cmd[0],flush=True)
            marker=project/'extension-result'
            marker.unlink(missing_ok=True)
            r=subprocess.run(['sandbox-exec','-f',profile,*cmd],cwd=project,env=env,timeout=15,input=b"",capture_output=True)
            print((r.stdout+r.stderr).decode()[:650])
            print('exit',r.returncode,flush=True)
            if '--mode' in cmd:
                print('extension read:',marker.read_text() if marker.exists() else 'did not run')
            if r.returncode and cmd[0]=='node':
                break
    for s in listeners:
        s.close()
