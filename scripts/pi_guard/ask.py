#!/opt/homebrew/bin/python3 -I
"""claude-ask and codex-review inside guarded Pi. The work happens in the host bridge."""
import http.client
import json
import os
from pathlib import Path
import sys

USAGE = dict(
    claude="usage: claude-ask [--research] 'task'    (or pass the task on stdin)",
    codex='usage: codex-review [--uncommitted | --base BRANCH | --commit SHA]')


def main():
    name, args = Path(sys.argv[0]).name, sys.argv[1:]
    tool = 'codex' if name == 'codex-review' else 'claude'
    if args in (['-h'], ['--help']):
        print(USAGE[tool])
        return 0
    if tool == 'codex':
        if args in ([], ['--uncommitted']):
            request = dict(kind='uncommitted')
        elif len(args) == 2 and args[0] in ('--base', '--commit'):
            request = dict(kind=args[0][2:], value=args[1])
        else:
            sys.exit(USAGE[tool])
    else:
        kind = 'plan'
        if args[:1] == ['--research']:
            kind, args = 'research', args[1:]
        if len(args) > 1 or args[:1] and args[0].startswith('-'):
            sys.exit(USAGE[tool])
        task = args[0] if args else '' if sys.stdin.isatty() else sys.stdin.read()
        if not task.strip():
            sys.exit(USAGE[tool])
        request = dict(kind=kind, value=task)
    conn = http.client.HTTPConnection('127.0.0.1', int(os.environ['PI_CLOUD_PORT']), timeout=1900)
    conn.request('POST', '/run', json.dumps(request),
                 {'Authorization': 'Bearer '+os.environ['PI_CLOUD_TOKEN']})
    res = conn.getresponse()
    if res.status != 200:
        sys.exit(f'Cloud bridge refused: {res.status} {res.reason}')
    result = json.load(res)
    sys.stdout.write(result['out'])
    if result['err']:
        print(result['err'], file=sys.stderr)
    return 1 if result['code'] else 0


if __name__ == '__main__':
    sys.exit(main())
