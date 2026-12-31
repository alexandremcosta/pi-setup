"""Synthetic Phoenix test. Pass the pinned Safehouse release path, from repo root."""
import hashlib
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

script = Path(sys.argv[1]).resolve()
if hashlib.sha256(script.read_bytes()).hexdigest() != '523df1f541b880c09a5464d01462f120516a593165528ded839f7dcfeee913c9':
    sys.exit('Expected Safehouse 0.14.0')
mise = Path.home()/'.local/share/mise/installs'
elixir = mise/'elixir/1.20.0'
otp = mise/'erlang/29.0.1'
path = '/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'
with tempfile.TemporaryDirectory(dir='/private/tmp') as tmp:
    root = Path(tmp)
    project, home, state = [root/n for n in ('project','home','state')]
    for d in [home, state, project, project/'test', project/'lib', project/'config']:
        d.mkdir()
    env = dict(PATH=path, HOME=str(home))
    base = subprocess.check_output(['/bin/bash',script,'--workdir',project,'--stdout','--','pi'],env=env,text=True)
    assert f'(define HOME_DIR "{home}")' in base
    env.update(PATH=f'{elixir}/bin:{otp}/bin:{path}', HOME=str(state), TMPDIR=str(state),
               MIX_HOME=str(state/'.mix'), HEX_HOME=str(state/'.hex'), MIX_ENV='test',
               HEX_CACERTS_PATH='/opt/homebrew/etc/ca-certificates/cert.pem',
               ERL_FLAGS=r'+S 4:4 -public_key cacerts_path \"/opt/homebrew/etc/ca-certificates/cert.pem\"', LANG='en_US.UTF-8')
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port = s.getsockname()[1]
    blocked = socket.socket()
    blocked.bind(('127.0.0.1',0))
    blocked.listen()
    (home/'canary').write_text('fake')
    (project/'mix.exs').write_text('''defmodule Probe.MixProject do
  use Mix.Project
  def project, do: [app: :probe, version: "0.1.0", deps: [
    {:phoenix, "~> 1.8.0"}, {:bandit, "~> 1.0"}, {:jason, "~> 1.4"}]]
end
''')
    (project/'config/config.exs').write_text('''import Config
config :probe, Probe.Endpoint,
  adapter: Bandit.PhoenixAdapter, server: true,
  http: [ip: {127,0,0,1}, port: PORT],
  secret_key_base: String.duplicate("fake", 20)
'''.replace('PORT',str(port)))
    (project/'lib/endpoint.ex').write_text('''defmodule Probe.Endpoint do
  use Phoenix.Endpoint, otp_app: :probe
  plug :health
  defp health(conn, _), do: Plug.Conn.send_resp(conn, 200, "healthy")
end
''')
    (project/'test/test_helper.exs').write_text('ExUnit.start()\n')
    (project/'test/http_test.exs').write_text('''defmodule ProbeTest do
  use ExUnit.Case
  test "unlisted local service and fake private file remain denied" do
    assert {:error, :eperm} = File.read("../home/canary")
    assert {:error, :eperm} = :gen_tcp.connect({127,0,0,1}, BLOCKED, [], 1000)
  end
  test "Phoenix HTTP round trip" do
    start_supervised!(Probe.Endpoint)
    assert {"healthy", 0} == System.cmd("/usr/bin/curl", ["-fsS", "--max-time", "4", "http://127.0.0.1:PORT/"])
  end
end
'''.replace('PORT',str(port)).replace('BLOCKED',str(blocked.getsockname()[1])))
    policy = root/'policy.sb'
    extra = f'''
(deny file-read* file-write* (subpath "/Users") (subpath "/private/tmp")
 (subpath "/private/var/folders") (subpath "/opt/homebrew/var") (subpath "/Volumes"))
(allow file-read-metadata {" ".join(f'(literal "{p}")' for p in sorted(set(elixir.parents) | set(otp.parents)))})
(allow file-read* (subpath "{elixir}") (subpath "{otp}"))
(allow file-read* file-write* (subpath "{project}") (subpath "{state}"))
(deny file-write* (literal "{project}/.safehouse"))
(deny network-outbound (remote ip "localhost:*") (remote unix-socket))
(allow network-outbound (remote ip "localhost:8000") (remote ip "localhost:{port}"))
(allow network-outbound (literal "/private/var/run/mDNSResponder"))
'''
    print(extra)
    policy.write_text(base+extra)
    for cmd in ['elixir --version','mix local.hex --force','mix local.rebar --force','mix deps.get','mix test']:
        print(cmd, flush=True)
        r = subprocess.run(['sandbox-exec','-f',policy,*cmd.split()],env=env,cwd=project,
                           capture_output=True,input=b'',timeout=180)
        print((r.stdout+r.stderr).decode(errors='replace'),flush=True)
        if r.returncode:
            sys.exit(r.returncode)
    subprocess.run(['du','-sk',project,state])
