"""Run one authorized cloud CLI check against a fresh synthetic repository."""
import json
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

mode, attempt = sys.argv[1:]
out = Path("results/native-modes-v1", attempt).resolve()
out.mkdir(parents=True)
with tempfile.TemporaryDirectory(dir="/private/tmp") as tmp:
    def git(*args):
        return sp.check_output(["git", *args], cwd=tmp).decode()

    git("init", "-q")
    source = Path(tmp, "quota.ex")
    source.write_text("defmodule Quota do\n  # Admit only when one more job fits.\n  def admit?(used, limit), do: used < limit\nend\n")
    git("add", "quota.ex")
    git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-qm", "baseline")
    source.write_text(source.read_text().replace(" < ", " <= "))
    before = git("diff", "HEAD")
    (out / "fixture.diff").write_text(before)
    report = out / "report.md"
    claude = ["claude", "--restricted", "--strict-mcp-config", "--no-session-persistence"]
    args = {
        "plan": claude + ["--permission-mode", "plan", "--tools", "Read,Glob,Grep", "-p",
            "Read quota.ex. Return the full Markdown plan in your final response to fix the boundary bug. Include scope, constraints and acceptance checks. Under 120 words. Do not edit or execute code."],
        "research": claude + ["--tools", "WebSearch,WebFetch,Workflow,Agent", "--allowedTools", "WebSearch,WebFetch,Workflow,Agent", "-p",
            "/deep-research Does Elixir Enum.take/2 support negative counts? Use only official HexDocs, at most two sources. Return a Markdown answer with links and uncertainty under 100 words."],
        "review": ["codex", "exec", "--ephemeral", "--sandbox", "read-only", "review", "--no-read-memories", "--uncommitted", "-o", str(report)]
    }[mode]
    start = time.monotonic()
    with (out / ("stdout.txt" if mode == "review" else "report.md")).open("w") as stdout, (out / "stderr.txt").open("w") as stderr:
        try:
            status = sp.run(args, cwd=tmp, stdin=sp.DEVNULL, stdout=stdout, stderr=stderr, timeout=300).returncode
        except sp.TimeoutExpired:
            status = "timeout"
    result = dict(args=args, status=status, seconds=round(time.monotonic()-start, 1),
                  diff_unchanged=before == git("diff", "HEAD"), files=git("status", "--short", "-uall"))
    (out / "result.json").write_text(json.dumps(result, indent=2)+"\n")
    print(result)
