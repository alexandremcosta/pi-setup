"""Run Claude's native workflow on an authorized public question only."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = "WebSearch,WebFetch,Workflow,Agent"


def run(question):
    command = [
        "claude", "--settings", '{"enableWorkflows":true}', "--restricted",
        "--strict-mcp-config", "--no-session-persistence", "--tools", TOOLS,
        "--allowedTools", TOOLS, "--verbose", "--output-format", "stream-json",
        "-p", f"/deep-research {question.strip()}\nReturn a cited Markdown report. "
        "Distinguish pages read from search summaries. If the native workflow "
        "is unavailable, stop without using any other method.",
    ]
    with tempfile.TemporaryDirectory() as cwd:
        process = subprocess.run(command, cwd=cwd, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, text=True, check=True)
    return extract(json.loads(line) for line in process.stdout.splitlines())


def extract(events):
    registered = called = started = finished = False
    result = {}
    for event in events:
        if event.get("subtype") == "init":
            registered = "deep-research" in event.get("slash_commands", [])
        if event["type"] == "assistant":
            for block in event["message"]["content"]:
                if block.get("type") == "tool_use" and block.get("name") == "Workflow":
                    called = True
        if called and event.get("subtype") == "task_started":
            started = True
        if started and event.get("subtype") == "task_notification":
            finished = event.get("status") == "completed"
        if finished and event["type"] == "result":
            result = event
    text = result.get("result", "").strip()
    if not (registered and called and finished and result.get("subtype") == "success"
            and not result.get("is_error") and not result.get("permission_denials") and text):
        raise SystemExit("Native research unverified or incomplete. No report saved.")
    return text


if __name__ == "__main__":
    if len(sys.argv) != 3 or not sys.argv[1].strip():
        raise SystemExit('Usage: pi_deep_research.py "public question" new-report.md')
    path = Path(sys.argv[2])
    if path.exists() or not path.parent.is_dir():
        raise SystemExit("Choose an unused report path in an existing directory.")
    report = run(sys.argv[1])
    with path.open("x") as file:
        file.write(report + "\n")
