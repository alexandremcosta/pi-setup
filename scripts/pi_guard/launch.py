#!/opt/homebrew/bin/python3 -I
"""Project-only macOS launcher. Never fall back to the host Pi."""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import shutil
import stat
import threading
import socket
import subprocess as sp
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cloud
import gateway

HOME = Path.home()
BREW = '/opt/homebrew'
PATH = BREW+'/bin:/usr/bin:/bin:/usr/sbin:/sbin'
PG = BREW+'/opt/postgresql@18/bin'
CA = BREW+'/etc/ca-certificates/cert.pem'
SHA = '523df1f541b880c09a5464d01462f120516a593165528ded839f7dcfeee913c9'


def safehouse(root, agent):
    tool = HERE/'safehouse.sh'
    if hashlib.sha256(tool.read_bytes()).hexdigest() != SHA:
        sys.exit('Missing or changed Safehouse 0.14.0')
    neutral = root/'neutral'
    neutral.mkdir(exist_ok=True)
    base = sp.check_output(['/bin/bash', tool, '--workdir', neutral, '--stdout', '--', agent],
                           cwd=neutral, env=dict(PATH=PATH, HOME=str(neutral)), text=True)
    if f'(define HOME_DIR "{neutral}")' not in base:
        sys.exit('Unexpected Safehouse policy')
    return base


def policy(root, project, data, runtime, ports):
    base = safehouse(root, 'pi')
    base += f'''
(deny file-read* file-write* (subpath "/Users") (subpath "/private/tmp")
 (subpath "/private/var/folders") (subpath "/Volumes") (subpath "/usr/local") (subpath "/opt"))
(allow file-read* (subpath "{BREW}/bin") (subpath "{BREW}/opt") (subpath "{BREW}/lib")
 (subpath "{BREW}/Cellar") (subpath "{BREW}/etc/ca-certificates") (subpath "{BREW}/etc/openssl@3"))
(allow file-read-metadata (literal "/opt") (literal "{BREW}") (literal "{BREW}/etc"))
(deny network-outbound network-bind network-inbound)
(deny network-outbound (remote ip) (remote ip "localhost:*") (remote unix-socket))
(deny network-bind network-inbound (local ip))
(allow file-read* (subpath "{BREW}/share/postgresql@18"))
'''
    base += '(deny file-read* file-write* file-ioctl (regex #"^/dev/(ttys|pty)"))\n'
    for fd in (0,1,2):
        if os.isatty(fd):
            tty = os.ttyname(fd)
            if re.fullmatch(r'/dev/ttys[0-9]+',tty):
                base += f'(allow file-read* file-write* file-ioctl (literal "{tty}"))\n'
    db = base + f'''
(allow file-read* file-write* (subpath "{root}/db") (subpath "{root}/sock"))
(allow network-bind network-inbound network-outbound (subpath "{root}/sock"))
(allow ipc-sysv-shm)
'''
    access = [project, data, *runtime]
    parents = sorted({parent for d in access for parent in d.parents})
    client = base + f'''
(allow file-read-metadata {" ".join(f'(literal "{p}")' for p in parents)})
(allow file-read* {" ".join(f'(subpath "{p}")' for p in runtime)}
 (subpath "{root}/tools") (subpath "{root}/sock"))
(allow file-read* file-write* (subpath "{project}") (subpath "{data}") (subpath "{root}/state"))
(deny file-write* (subpath "{project}/.git/hooks") (literal "{project}/.git/config")
 (literal "{project}/.safehouse"))
{f'(deny file-write* (literal "{project}/.git"))' if (project/'.git').exists() else ''}
(deny file-read* file-write* (literal "{project}/.env") (literal "{project}/.env.local"))
(allow network-outbound {" ".join(f'(remote ip "localhost:{p}")' for p in ports)}
 (remote unix-socket (path-literal "{root}/sock/.s.PGSQL.55439")))
(allow network-bind network-inbound (local ip "localhost:*"))
'''
    (root/'db.sb').write_text(db)
    (root/'client.sb').write_text(client)


def sandbox(root, role='client'):
    return ['/usr/bin/sandbox-exec','-f',root/(role+'.sb')]


@contextlib.contextmanager
def postgres(root):
    db, sock = root/'db', root/'sock'
    db.mkdir()
    sock.mkdir()
    opts = dict(cwd=db, env=dict(PATH=PG+':'+PATH, HOME=str(db), TMPDIR=str(sock), LANG='en_US.UTF-8'),
                stdin=sp.DEVNULL, start_new_session=True)
    prefix = sandbox(root,'db')
    sp.run(prefix+[PG+'/initdb','-D',db,'-U','bootstrap','--auth-local=trust','--auth-host=reject',
                   '--locale=C','-E','UTF8','--no-sync'], **opts, stdout=sp.DEVNULL, check=True)
    with (root/'postgres.log').open('w') as log:
        proc = sp.Popen(prefix+[PG+'/postgres','-D',db,'-k',sock,'-p','55439','-h','',
                                '-c','shared_buffers=16MB','-c','unix_socket_permissions=0700'],
                        **opts, stdout=log, stderr=log)
        try:
            for _ in range(120):
                if proc.poll() is not None:
                    sys.exit('Private PostgreSQL could not start')
                if 'ready to accept connections' in (root/'postgres.log').read_text():
                    break
                time.sleep(.1)
            else:
                sys.exit('Private PostgreSQL timeout')
            sql = prefix+[PG+'/psql','-h',sock,'-p','55439','-d','postgres','-XAt','-U']
            sp.run(sql+['bootstrap','-c','CREATE ROLE app LOGIN CREATEDB NOSUPERUSER'],
                   **opts, check=True, stdout=sp.DEVNULL)
            (db/'pg_hba.conf').write_text('local all app trust\nlocal all all reject\n')
            proc.send_signal(signal.SIGHUP)
            for _ in range(50):
                result = sp.run(sql+['bootstrap','-c','SELECT 1'], **opts, capture_output=True)
                if b'pg_hba.conf rejects' in result.stderr:
                    break
                time.sleep(.1)
            else:
                sys.exit('Database role restriction failed')
            sp.run(sql+['app','-c','SELECT 1'], **opts, check=True, stdout=sp.DEVNULL)
            yield
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                try:
                    proc.wait(timeout=10)
                except sp.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def main(stack, root, args):
    project = Path.cwd().resolve()
    if not project.is_relative_to(HOME/'Code') or project == HOME/'Code':
        sys.exit('Start pi inside a project under ~/Code. No unsandboxed fallback.')
    if not re.fullmatch(r'/Users/[a-zA-Z0-9_./ +@-]+',str(project)):
        sys.exit('Unsupported project path')
    # All host-side writes are to fresh directories. Persistent contents are used only inside Seatbelt.
    data = HOME/'.local/share/pi-guard-data'/hashlib.sha256(os.fsencode(project)).hexdigest()[:24]
    data.mkdir(mode=0o700, parents=True, exist_ok=True)
    if data.resolve()!=data:
        sys.exit('Unexpected symlink in project state')
    tools, state = root/'tools', root/'state'
    tools.mkdir()
    agent = state/'.pi/agent'
    agent.mkdir(parents=True)
    guide = (HERE/'guide.md').read_text()
    if not (project/'mix.exs').is_file():
        guide = '\n'.join(line for line in guide.splitlines() if not line.startswith(
            ('- Elixir','- A fresh','- Common Mix','- Use `mix phx')))
    (agent/'AGENTS.md').write_text(guide)
    (tools/'pi-help').write_text("#!/bin/sh\ncat <<'GUIDE'\n"+guide+"GUIDE\n")
    (tools/'pi-help').chmod(0o700)
    for name in ('claude-ask','codex-review'):
        (tools/name).write_bytes((HERE/'ask.py').read_bytes())
        (tools/name).chmod(0o700)
    for name in ('mix','local.exs','check.cjs'):
        (tools/name).write_bytes((HERE/name).read_bytes())
    (tools/'mix').chmod(0o700)
    # Only select known installed versions. Do not evaluate project mise hooks on the host.
    installs = HOME/'.local/share/mise/installs'
    elixir, otp = installs/'elixir/1.20.0', installs/'erlang/29.0.1'
    versions = project/'.tool-versions'
    if versions.is_file() and not versions.is_symlink():
        with os.fdopen(os.open(versions,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
            for line in f.read(4096).decode(errors='replace').splitlines():
                fields = line.split()
                if len(fields)<2 or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)+(?:-otp-\d+)?', fields[1]):
                    continue
                if fields[0]=='elixir':
                    elixir = installs/'elixir'/fields[1]
                if fields[0]=='erlang':
                    otp = installs/'erlang'/fields[1]
    mix = (project/'mix.exs').is_file()
    if mix and not ((elixir/'bin/mix').is_file() and (otp/'bin/erl').is_file()):
        sys.exit('Install the project Elixir and Erlang versions in mise first.')
    proxy = gateway.start(stack,gateway.HTTPS)
    relay = gateway.start(stack,gateway.Inference)
    source = json.loads((HOME/'.pi/agent/models.json').read_text())['providers']['omlx']
    provider = dict(api=source['api'],baseUrl=f'http://127.0.0.1:{relay.server_port}/v1',
                    apiKey=relay.token,models=[m for m in source['models'] if m['id'] in ('muse','qwen4')])
    (agent/'models.json').write_text(json.dumps(dict(providers=dict(omlx=provider))))
    bridge = cloud.start(stack, project, lambda agent: safehouse(root, agent), PATH, CA)
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port = s.getsockname()[1]
    policy(root,project,data,[elixir,otp],[proxy.server_port,relay.server_port,bridge.server_port,port])
    path = f'{tools}:{elixir}/bin:{otp}/bin:{PG}:{PATH}'
    settings = json.loads((HOME/'.pi/agent/settings.json').read_text())
    settings = {k:settings[k] for k in ('defaultProvider','defaultModel','defaultThinkingLevel',
                'modelThinkingLevels','compaction','theme','lastChangelogVersion') if k in settings}
    settings.update(shellPath='/bin/bash',shellCommandPrefix='export PATH='+path)
    (agent/'settings.json').write_text(json.dumps(settings))
    https = f'http://127.0.0.1:{proxy.server_port}'
    local = '127.0.0.1,localhost,::1'
    env = dict(PATH=path,HOME=str(state),TMPDIR=str(state),LANG='en_US.UTF-8',SHELL='/bin/bash',
               TERM=os.environ.get('TERM','xterm-256color'),PI_CODING_AGENT_DIR=str(agent),
               GIT_CONFIG_SYSTEM='/dev/null',
               PGHOST=str(root/'sock'),PGPORT='55439',PGUSER='app',PGDATABASE='postgres',PORT=str(port),
               PI_MIX=str(elixir/'bin/mix'),PI_CONFIG=str(tools/'local.exs'),
               MIX_HOME=str(data/'mix'),HEX_HOME=str(data/'hex'),HEX_CACERTS_PATH=CA,
               ERL_FLAGS=r'-public_key cacerts_path \"'+CA+r'\"',
               PI_CLOUD_PORT=str(bridge.server_port),PI_CLOUD_TOKEN=bridge.token,
               HTTPS_PROXY=https,https_proxy=https,NO_PROXY=local,no_proxy=local)
    def run(*cmd, **kwargs):
        return sp.run(sandbox(root)+list(cmd),env=env,**kwargs)
    check = args == ['--guard-check']
    if mix and args not in (['--version'], ['--help']):
        stack.enter_context(postgres(root))
        run('/bin/sh','-ec','test -d "$MIX_HOME/archives" || "$PI_MIX" local.hex --force; "$PI_MIX" local.rebar --if-missing --force',
            cwd=state,stdout=sp.DEVNULL,check=True)
    # Node may abort when it tries to stat a redirected, inaccessible log.
    def pipe(stream):
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            return stream
        reader, writer = os.pipe()
        def copy():
            with os.fdopen(reader, 'rb', buffering=0) as src:
                shutil.copyfileobj(src, stream.buffer)
                stream.buffer.flush()
        thread = threading.Thread(target=copy, daemon=True)
        thread.start()
        stack.callback(thread.join, 2)
        stack.callback(os.close, writer)
        return writer
    if check:
        (root/'outside').write_text('fake')
        return run('node',tools/'check.cjs',str(root/'outside'),str(project),str(int(mix)),
                   stdout=pipe(sys.stdout),stderr=pipe(sys.stderr)).returncode
    return run(BREW+'/bin/pi','--offline','--no-mcp','--no-extensions','--no-skills',
               '--session-dir',str(data/'sessions'),*args,stdout=pipe(sys.stdout),stderr=pipe(sys.stderr)).returncode


if __name__ == '__main__':
    os.umask(0o077)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    signal.signal(signal.SIGHUP, lambda *_: sys.exit(129))
    with tempfile.TemporaryDirectory(dir='/private/tmp') as tmp, contextlib.ExitStack() as stack:
        sys.exit(main(stack,Path(tmp),sys.argv[1:]))
