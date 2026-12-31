"""Host bridge: Pi asks, Claude or Codex runs outside Pi's sandbox in a narrower one of its own.

The request chooses among fixed commands. It never supplies a path or a flag.
"""
import json
import os
from pathlib import Path
import re
import secrets
import select
import signal
import socket
import subprocess as sp
import tempfile
import threading
import tomllib

import gateway

HOME = Path.home()
TIMEOUT = 1800
# The first character excludes '-', so a ref can never be read as an option.
REF = r'[A-Za-z0-9_][A-Za-z0-9_./~^-]{0,199}'


class Bridge(gateway.Handler):
    def do_POST(self):
        if self.path != '/run' or not secrets.compare_digest(
                self.headers.get('Authorization', ''), 'Bearer '+self.server.token):
            return self.send_error(403)
        try:
            n = int(self.headers.get('Content-Length', 0))
            if not 0 < n <= 100000:
                return self.send_error(413)
            request = json.loads(self.rfile.read(n))
            kind, value = request['kind'], request.get('value', '')
            if kind not in ('plan', 'research', 'uncommitted', 'base', 'commit') or not isinstance(value, str):
                raise ValueError
            if kind in ('base', 'commit') and not re.fullmatch(REF, value):
                raise ValueError
            if kind in ('plan', 'research') and not value.strip():
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.send_error(400)
        if not self.server.busy.acquire(blocking=False):
            return self.send_error(429, 'A cloud task is already running')
        try:
            result = self.server.run(kind, value, self.connection)
        except OSError as error:
            result = dict(code=1, out='', err=f'Bridge could not start the tool: {error.strerror}')
        finally:
            self.server.busy.release()
        body = json.dumps(result).encode()
        try:
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            self.close_connection = True


def profile(base, project, home, proxy_port, extra):
    return base+f'''
(deny file-read* file-write* (subpath "/Users") (subpath "/private/tmp")
 (subpath "/private/var/folders") (subpath "/Volumes"))
(deny network-outbound network-bind network-inbound)
;; Safehouse's filtered allows outrank the unfiltered deny, so name the filters too.
(deny network-outbound (remote ip) (remote ip "localhost:*") (remote unix-socket))
(deny network-bind network-inbound (local ip))
(allow network-outbound (remote ip "localhost:{proxy_port}"))
(allow file-read-metadata (subpath "/Users") (literal "/private/tmp"))
(allow file-read* (subpath "{project}"))
(deny file-read* (literal "{project}/.env") (literal "{project}/.env.local"))
(allow file-read* file-write* (subpath "{home}"))
(deny file-read* file-write* file-ioctl (regex #"^/dev/(ttys|pty)"))
{extra}
'''


def start(stack, project, render, path, ca):
    """render(agent) returns the Safehouse base policy for 'pi' or 'claude'."""
    proxy = gateway.start(stack, gateway.HTTPS)
    server = gateway.start(stack, Bridge)
    server.token = secrets.token_hex(24)
    server.busy = threading.Lock()
    stopping = threading.Event()

    def stop():
        # The request thread owns the subprocess: wait for it to kill the group and clean up.
        stopping.set()
        if server.busy.acquire(timeout=10):
            server.busy.release()

    stack.callback(stop)
    bases = dict(claude=render('claude'), codex=render('pi'))
    # Outside everything Pi can write, so it cannot plant settings or links here.
    homes = HOME/'.local/share/pi-guard-cloud'
    homes.mkdir(mode=0o700, parents=True, exist_ok=True)
    url = f'http://127.0.0.1:{proxy.server_port}'

    def run(kind, value, client):
        tool = 'claude' if kind in ('plan', 'research') else 'codex'
        binary = HOME/'.local/bin'/tool
        if not binary.exists():
            return dict(code=1, out='', err=f'{tool} is not installed on this Mac')
        binary = binary.resolve()
        with tempfile.TemporaryDirectory(dir=homes) as folder:
            home = Path(folder)
            (home/'tmp').mkdir()
            env = dict(PATH=path, HOME=str(home), TMPDIR=str(home/'tmp'), USER=os.environ['USER'],
                       LANG='en_US.UTF-8', GIT_CONFIG_SYSTEM='/dev/null', SSL_CERT_FILE=ca, HTTPS_PROXY=url, https_proxy=url)
            cwd, stdin = project, None
            if tool == 'claude':
                (home/'Library').mkdir()
                (home/'Library/Keychains').symlink_to(HOME/'Library/Keychains')
                env['CLAUDE_CODE_TMPDIR'] = str(home/'tmp')
                extra = f'(allow file-read* (literal "{binary}") (subpath "{HOME}/Library/Keychains"))'
                cmd = [binary, '--restricted', '--strict-mcp-config', '--no-session-persistence']
                if kind == 'plan':
                    cmd += ['--permission-mode', 'plan', '--tools', 'Read,Glob,Grep', '-p']
                else:
                    cwd = home/'tmp'
                    cmd += ['--tools', 'WebSearch,WebFetch', '--allowedTools', 'WebSearch,WebFetch', '-p']
                stdin = value
                readable = project if kind == 'plan' else cwd
            else:
                codex = home/'.codex'
                codex.mkdir()
                auth = HOME/'.codex/auth.json'
                (codex/'auth.json').symlink_to(auth)
                env['CODEX_HOME'] = str(codex)
                extra = (f'(allow file-read* (subpath "{binary.parent.parent}"))\n'
                         f'(allow file-read* file-write* (literal "{auth}"))')
                # Seatbelt cannot nest, so ours is Codex's only sandbox.
                cmd = [binary, 'exec', '--ephemeral', '--ignore-rules',
                       '--dangerously-bypass-approvals-and-sandbox', 'review', '--no-read-memories']
                # Only the model and effort come from the personal config: no MCP, hooks or trust.
                config = HOME/'.codex/config.toml'
                user = tomllib.loads(config.read_text()) if config.is_file() else {}
                if user.get('model'):
                    cmd += ['--model', user['model']]
                if user.get('model_reasoning_effort'):
                    cmd += ['--effort', user['model_reasoning_effort']]
                cmd += ['--uncommitted'] if kind == 'uncommitted' else ['--'+kind, value]
                readable = project
            sb = home.with_suffix('.sb')
            sb.write_text(profile(bases[tool], readable, home, proxy.server_port, extra))
            try:
                return execute(['/usr/bin/sandbox-exec', '-f', sb, *cmd], cwd, env, stdin, client, home, tool, stopping)
            finally:
                sb.unlink()

    server.run = run
    return server


def execute(cmd, cwd, env, stdin, client, home, tool, stopping):
    """Run to completion, or stop the whole process group if the caller goes away."""
    (home/'stdin').write_text(stdin or '')
    with (home/'stdin').open() as inp, (home/'out').open('w+') as out, (home/'err').open('w+') as err:
        proc = sp.Popen(cmd, cwd=cwd, env=env, stdin=inp, stdout=out, stderr=err, start_new_session=True)
        reason = ''
        try:
            for _ in range(TIMEOUT):
                try:
                    proc.wait(timeout=1)
                    break
                except sp.TimeoutExpired:
                    ready = select.select([client], [], [], 0)[0]
                    if stopping.is_set() or ready and not client.recv(1, socket.MSG_PEEK):
                        reason = 'Cancelled'
                        break
            else:
                reason = f'Timed out after {TIMEOUT} seconds'
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
        out.seek(0)
        err.seek(0)
        text, errors = out.read(), err.read()
    code = 1 if reason else proc.returncode
    if not code and not text.strip():
        code, reason = 1, 'The tool returned no report'
    # Codex writes its whole transcript to stderr, so pass on only its error lines.
    # Claude writes only warnings there.
    if tool == 'codex':
        errors = '\n'.join(line for line in errors.splitlines() if line.startswith('ERROR')) if code else ''
    return dict(code=code, out=text, err='\n'.join(filter(None, [reason, errors[-4000:]])))
