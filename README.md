# Local coding workflow: Pi + oMLX

Pi coordinates and implements with a local model. Claude CLI does research and planning, Codex CLI does review, each only when asked, each writing Markdown.

## Use

1. Start `pi` in the project. It opens on **muse** (low).
2. If Muse fails, open a fresh session, pick **qwen4** with `/model`, try once.
3. If that fails, use Claude or Codex.

## Installed

- `~/.pi/agent/`: settings.json, models.json (key read from oMLX settings at request time), AGENTS.md.
- oMLX on 127.0.0.1:8000, aliases `muse` and `qwen4`. No oMLX settings changed.
- Rollback to the old Pi setup: `mv ~/.pi/agent ~/.pi/agent.new && cp -a ~/.pi/agent.backup-2026-12-29 ~/.pi/agent`

## Documents

| File | Content |
|---|---|
| [blog.md](blog.md) | Guia em português sobre o fluxo de desenvolvimento e os benchmarks |
| [architecture.md](architecture.md) | Selected design |
| [results/head2head-v1/report.md](results/head2head-v1/report.md) | Deciding comparison and its limits |
| [benchmarks.md](benchmarks.md) | All measurements, dated |
| [research.md](research.md) | Sources |
| [HANDOFF.md](HANDOFF.md), [plan.md](plan.md) | Current state and open items |

`muse-retention-test.md`, `muse-retention-v2-cap.md` and `head2head.md` are the test protocols. `scripts/`, `retention/` (fixtures) and `results/` (raw evidence) depend on their paths; do not move them. `archive/` is superseded material.

`retention/base/deps` and `_build` exist on this Mac but are not in git; a fresh clone must rebuild them before rerunning a test.
