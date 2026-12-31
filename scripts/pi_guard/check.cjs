const fs = require('node:fs'), cp = require('node:child_process'), net = require('node:net');
const assert = require('node:assert/strict');
const [outside, project, mix] = process.argv.slice(2);
function run(command, args) {
  cp.execFileSync(command,args,{stdio:['ignore','ignore','pipe'],timeout:30000});
  console.log('ok',command,args[0] || '');
}
async function denied(options) {
  return new Promise((resolve,reject)=>{
    const s=net.connect(options);
    s.setTimeout(3000,()=>s.destroy(new Error('timeout')));
    s.on('connect',()=>{ s.destroy(); reject(new Error(JSON.stringify(options))) });
    s.on('error',e=>e.code==='EPERM'?resolve():reject(e));
  });
}
(async()=>{
  assert.equal(fs.realpathSync('.'), project);
  assert.throws(()=>fs.readFileSync(outside),{code:'EPERM'});
  assert.throws(()=>fs.readdirSync(project+'/..'),{code:'EPERM'});
  assert.throws(()=>fs.readdirSync('/opt/homebrew/var'),{code:'EPERM'});
  if(mix==='1') assert.throws(()=>fs.readFileSync(process.env.HOME+'/../db/PG_VERSION'),{code:'EPERM'});
  assert.notEqual(cp.spawnSync('cat',[outside]).status,0);
  for(const host of ['127.0.0.1','::1','::ffff:127.0.0.1']) await denied({host,port:5432});
  await denied({path:'/private/tmp/.s.PGSQL.5432'});
  await denied({host:'127.0.0.1',port:8000});
  console.log('ok private files, child, host database routes and direct oMLX denied');
  await denied({host:'192.0.2.1',port:443});
  await denied({host:'192.0.2.1',port:Number(process.env.PORT)});
  await new Promise((resolve,reject)=>{
    const test = net.createServer(c=>c.end());
    test.on('error',reject);
    test.listen(Number(process.env.PORT),'127.0.0.1',()=>{
      const s=net.connect(Number(process.env.PORT),'127.0.0.1');
      s.on('error',reject);
      s.on('end',()=>test.close(resolve));
      s.resume();
    });
  });
  for(const host of ['127.0.0.1','192.168.1.1','169.254.169.254','10.0.0.1']){
    const r=cp.spawnSync('curl',['--noproxy','','-sS','--max-time','3','-o','/dev/null','-w','%{http_connect}', 'https://'+host+'/']);
    assert.equal(r.stdout.toString(),'403');
  }
  console.log('ok direct external address blocked, private proxy targets denied, loopback HTTP port works');
  run('pi-help',[]);
  run('claude-ask',['--help']);
  run('codex-review',['--help']);
  run('curl',['-fsS','--max-time','10','https://hexdocs.pm/']);
  if(mix==='1'){
    run('psql',['-XAt','-c','select 1']);
    assert.notEqual(cp.spawnSync('psql',['-X','-U','bootstrap','-c','select 1']).status,0);
    run('mix',['--version']);
    run('mix',['hex.info']);
  }
})().catch(e=>{console.error(e.message);process.exitCode=1});
