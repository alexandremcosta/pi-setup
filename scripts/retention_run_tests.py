"""Run a candidate tree's tests inside the sandbox with a fresh PostgreSQL cluster. Never on the host."""
import os, re, shutil, signal, subprocess, sys, time
from pathlib import Path
import retention_sandbox as s

PROGRESS = s.ROOT / "retention" / "progress.log"

def log(*parts):
    line = time.strftime("%H:%M:%S ") + " ".join(map(str, parts))
    print(line, flush=True)
    with PROGRESS.open("a") as f:
        f.write(line + "\n")

def run_tree(tree, timeout=240):
    """tree: directory holding the complete project (no deps, no _build). Returns a result dict."""
    run = s.scratch()
    log("test run started:", Path(tree).name, "(sandboxed, fresh database)")
    try:
        app = run / "app"
        shutil.copytree(tree, app, symlinks=False)
        for name in ("deps", "_build"):
            shutil.copytree(s.BUILD / name, app / name, symlinks=True)
        pg = run / "pg"
        script = f"""
set -e
initdb -D {pg} -U postgres --auth=trust -E UTF8 --no-sync >/dev/null
pg_ctl -D {pg} -w -l {run}/pg.log -o "-k {run} -c listen_addresses='' -c fsync=off" start >/dev/null
trap 'pg_ctl -D {pg} -m immediate stop >/dev/null' EXIT
createdb -h {run} -U postgres shop_test
mix ecto.migrate --quiet 2>&1
mix test --seed 0 --max-failures 30 2>&1
"""
        env = s.env(run, MIX_ENV="test", PGHOST=str(run), MIX_HOME=str(run / "mix"), MIX_ARCHIVES=str(Path.home() / ".mix/archives"), HEX_OFFLINE="1",
                    MIX_OS_CONCURRENCY_LOCK="0", MIX_OS_DEPS_COMPILE_PARTITION_COUNT="1", ELIXIR_ERL_OPTIONS="+fnu")
        outlog = run / "out.log"
        with outlog.open("w") as f:
            p = subprocess.Popen(s.command(run, ["/bin/sh", "-c", script], read=[Path.home() / ".mix/archives"]), env=env, cwd=app, stdin=subprocess.DEVNULL, stdout=f,
                                 stderr=subprocess.STDOUT, start_new_session=True)
            try:
                code = p.wait(timeout)
            except subprocess.TimeoutExpired:
                code = "timeout"
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if (pg / "postmaster.pid").exists():
            try:
                os.kill(int((pg / "postmaster.pid").read_text().split()[0]), signal.SIGQUIT)
            except (ProcessLookupError, ValueError):
                pass
        out = outlog.read_text(errors="replace").replace(str(run), "<run>")
        total, failures = 0, None
        for line in re.findall(r"^Result: (.*)$", out, re.M):
            frac = re.search(r"(\d+)/(\d+) passed", line)
            whole = re.search(r"^(\d+) passed", line)
            bad = re.search(r"(\d+) failed", line)
            if frac:
                total, failures = int(frac[2]), int(frac[2]) - int(frac[1])
            elif whole:
                total, failures = int(whole[1]) + (int(bad[1]) if bad else 0), int(bad[1]) if bad else 0
            elif bad:
                total, failures = int(bad[1]), int(bad[1])
        log("test run finished: exit", code, "tests", total, "failures", failures)
        return dict(exit=code, tests=total, failures=failures, ok=code == 0 and failures == 0, output=out[-12000:])
    finally:
        shutil.rmtree(run, ignore_errors=True)

if __name__ == "__main__":
    r = run_tree(Path(sys.argv[1]))
    print(r.pop("output")[-6000:])
    print(r)
