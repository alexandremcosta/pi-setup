"""Offline Pi RPC integration check. Run from pi-setup. No inference or private project."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory(dir=Path.cwd(),prefix="guard-check-") as folder:
    fixture = Path(folder)
    for name in ('config','test','lib'):
        (fixture/name).mkdir()
    (fixture/'mix.exs').write_text('''defmodule Demo.MixProject do
  use Mix.Project
  def project, do: [app: :demo, version: "0.1.0", deps: [
    {:ecto_sql, "~> 3.14"}, {:postgrex, ">= 0.0.0"}]]
end
''')
    (fixture/'config/config.exs').write_text('''import Config
config :demo, ecto_repos: [Demo.Repo]
config :demo, Demo.Repo, hostname: "localhost", username: "postgres", database: "demo_test"
config :demo, Demo.Endpoint, http: [ip: {0,0,0,0}, port: 4000]
''')
    (fixture/'lib/repo.ex').write_text('''defmodule Demo.Repo do
  use Ecto.Repo, otp_app: :demo, adapter: Ecto.Adapters.Postgres
end
defmodule Demo.Endpoint do
end
''')
    (fixture/'test/test_helper.exs').write_text('ExUnit.start()\n')
    (fixture/'test/db_test.exs').write_text('''defmodule DBTest do
  use ExUnit.Case
  test "private database and endpoint" do
    start_supervised!(Demo.Repo)
    assert [["demo_test", "app", nil]] = Demo.Repo.query!("select current_database(), current_user, inet_server_addr()").rows
    http = Application.fetch_env!(:demo, Demo.Endpoint)[:http]
    assert http[:ip] == {127,0,0,1}
    assert http[:port] == String.to_integer(System.fetch_env!("PORT"))
  end
end
''')
    proc = subprocess.Popen([sys.argv[1], '--no-session','--mode','rpc'], cwd=fixture,
                            stdout=subprocess.PIPE,stdin=subprocess.PIPE,text=True)
    try:
        for msg in [dict(type='get_state'),dict(type='bash',command='pi-help >/dev/null && mix deps.get && MIX_ENV=test mix ecto.create && mix test')]:
            print(json.dumps(msg),file=proc.stdin,flush=True)
            for line in proc.stdout:
                event = json.loads(line)
                if event['type']!='response':
                    continue
                if not event['success']:
                    sys.exit(event.get('error','RPC failure'))
                data = event['data']
                if msg['type']=='get_state':
                    print(data['model']['id'],data['thinkingLevel'],flush=True)
                else:
                    print(data['output'][-1500:],flush=True)
                    if data['exitCode'] or '1 passed' not in data['output']:
                        sys.exit('Fixture failed')
                break
            else:
                sys.exit('No response')
    finally:
        proc.stdin.close()
        proc.wait(timeout=20)
