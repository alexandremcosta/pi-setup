"""macOS sandbox-exec wrapper. Deny by default. Used for every model-written program and for Pi itself."""
import os, shutil, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "retention" / "base"
MISE = Path.home() / ".local/share/mise/installs"
ELIXIR = MISE / "elixir/1.20.0"
ERLANG = MISE / "erlang/29.0.1"
PGBIN = Path("/opt/homebrew/opt/postgresql@18/bin")

def q(p):
    return '"%s"' % str(p).replace('"', '')

def profile(run, read=(), port=None):
    sub = lambda ps: " ".join("(subpath %s)" % q(p) for p in ps)
    system = ["/usr", "/bin", "/sbin", "/System", "/Library/Apple", "/opt/homebrew", "/private/etc", "/private/var/db/timezone", "/private/var/select", "/dev"]
    rules = [
        "(version 1)", "(deny default)",
        "(allow process-fork)",
        "(allow process-exec %s)" % sub(["/usr", "/bin", "/opt/homebrew", ELIXIR, ERLANG, run]),
        "(allow signal (target same-sandbox))", "(allow process-info* (target same-sandbox))",
        "(allow sysctl-read)",
        "(allow file-read-metadata)",
        '(allow file-read* (literal "/") %s %s)' % (sub(system), sub([run, ELIXIR, ERLANG, *read])),
        "(deny file-read* (subpath \"/opt/homebrew/var\") (subpath \"/opt/homebrew/etc\"))",
        '(allow file-read* (subpath "/opt/homebrew/etc/openssl@3"))',
        '(allow file-write* %s (literal "/dev/null") (literal "/dev/tty"))' % sub([run]),
        '(allow file-ioctl (subpath "/dev"))',
        "(allow ipc-posix-shm*)", "(allow ipc-posix-sem*)", "(allow ipc-sysv-shm)", "(allow ipc-sysv-sem)",
        '(allow mach-lookup (global-name "com.apple.system.opendirectoryd.libinfo"))',
        "(allow network-bind (subpath %s))" % q(run),
        "(allow network-inbound (subpath %s))" % q(run),
        "(allow network-outbound (subpath %s))" % q(run),
    ]
    if port:
        rules.append('(allow network-outbound (remote ip "localhost:%d"))' % port)
    return "\n".join(rules)

def env(run, **extra):
    home = Path(run) / "home"
    home.mkdir(exist_ok=True)
    return dict(HOME=str(home), TMPDIR=str(run), LANG="en_US.UTF-8", LC_ALL="en_US.UTF-8",
                PATH="%s/bin:%s/bin:%s:/opt/homebrew/bin:/usr/bin:/bin" % (ELIXIR, ERLANG, PGBIN), **extra)

def command(run, argv, read=(), port=None):
    return ["/usr/bin/sandbox-exec", "-p", profile(run, read, port), *map(str, argv)]

def scratch():
    return Path(tempfile.mkdtemp(prefix="rt-", dir="/private/tmp")).resolve()
