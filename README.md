# A sandboxed local coding agent on macOS

My setup for everyday coding with [Pi](https://pi.dev/), a terminal coding agent, and models served on the same Mac by [oMLX](https://github.com/jundot/omlx). Pi reads and edits a project and runs its commands inside a macOS sandbox.

**[Read the article](blog.md)** for a normal session, how I chose the models, and the tradeoffs.

The general workflow applies to any language: work on one project, let the agent run the project's tests, read the diff, and keep it away from everything else. The launcher has only been exercised with Elixir toolchains and projects.

## What cloning gives you

You get the launcher, test fixtures, experiment scripts and recorded results. You don't get Pi, oMLX, model weights, credentials or my configuration. This is one machine's setup, not a portable installer.

The launcher expects:

- macOS, Homebrew under `/opt/homebrew` with Python and Node, and projects under `~/Code`. I tested macOS 27.0.1 and Pi 1.12.0.
- oMLX on `127.0.0.1:8000`, with its API key in `~/.omlx/settings.json`.
- A Pi provider named `omlx` in `~/.pi/agent/models.json` with models `muse` and `qwen4`, and an existing `~/.pi/agent/settings.json`.
- The [Safehouse 0.14.0 release script](https://github.com/eugene1g/agent-safehouse/releases/download/v0.14.0/safehouse.sh), checked against a pinned hash.

For **Elixir projects** it also needs Elixir and Erlang installed through mise (it defaults to 1.20.0 and 29.0.1, or reads `.tool-versions`) and Homebrew's `postgresql@18`.

## Start and check

For a first installation, download the Safehouse script and run this from the repository root:

```sh
sh scripts/pi_guard/install.sh /path/to/safehouse.sh
```

The installer refuses to replace an existing `~/.local/bin/pi`. It copies the launcher, so later edits in this repository don't change the installed one. `~/.local/bin` must come before Homebrew on `PATH`. In a new shell:

```sh
command -v pi        # should print ~/.local/bin/pi, expanded
cd ~/Code/my-project
pi --guard-check     # needs internet access
pi
```

The folder where you start is the boundary. The launcher refuses to start outside `~/Code`. The Homebrew `pi` binary is still unguarded, including for tools that call it by its full path.

To go back to unguarded Pi, see [installation and rollback](scripts/pi_guard/README.md#installation-and-rollback).

I run sessions in [Rex](https://www.superlogical.com/rex), a terminal multiplexer, to work with several agents across Git worktrees and to reach them from my iPad or phone. Rex is optional and isn't set up by this repository.

## Models and retries

| Use | Model | oMLX alias | Reasoning effort |
| --- | --- | --- | --- |
| Start here | Muse Glimmer 1.5 | `muse` | Low |
| Second attempt | Qwen4 35B-A3B | `qwen4` | High |

When Muse fails, I check the failing case, start a fresh session and choose `qwen4` with `/model`. The two don't fit in memory together, so oMLX swaps them. Starting fresh is a preference I haven't measured.

## Inside guarded Pi

Ask Pi to run `pi-help` for the [guide it receives at startup](scripts/pi_guard/guide.md). It has the usual shell tools, such as `curl`, and can use readable installed runtimes. Extensions, MCP servers and skills aren't loaded.

- **Files:** the project, per-project caches and sessions, and scratch space are writable. Git hooks and config are not, and `.git` can't be renamed or replaced. The root `.env` and `.env.local` are unreadable. Sessions and caches persist in `~/.local/share/pi-guard-data`, keyed by the project's path; renaming the folder starts fresh. Host Pi sessions aren't visible.
- **Network:** public HTTPS on port 443 goes through a proxy. Clients that ignore proxy settings, plain HTTP, SSH and LAN services don't work.
- **Credentials:** my personal and cloud credentials aren't available. The oMLX key stays in a relay outside the sandbox, which accepts only text chat requests for the two models. Claude and Codex are reached through the bridge below.

### Elixir and PostgreSQL

In a folder with `mix.exs`, each session starts a private PostgreSQL 18 server on a socket, with a non-superuser role that can create databases. It is deleted when Pi closes.

```sh
mix deps.get
MIX_ENV=test mix ecto.create
MIX_ENV=test mix ecto.migrate
mix test
mix phx.server       # Phoenix projects; use the assigned $PORT
```

Common Mix tasks are redirected to the private database. Custom configuration, aliases or unusual project layouts can bypass the redirect; the host database stays blocked. Projects without `mix.exs` get no database.

## Limitations

- This is process isolation, not a VM. The checks cover representative file and network routes.
- Anything the agent can read in the project can be sent over public HTTPS, or to Claude or Codex through the bridge. Keep secrets out of the checkout; only the two root env files are specifically excluded.
- Review edits, build scripts and hooks before running them outside the sandbox.
- In a linked Git worktree, the repository's Git data lives outside the folder, so Git commands inside guarded Pi should fail. I haven't tested this; run Git from the host.
- Python, TypeScript and Go projects haven't been tested. Runtimes installed under your home directory won't be readable, except the Elixir ones the launcher grants.
- I checked that two real projects' environments started, but didn't run their full test suites.

## Optional cloud tools

With Claude Code (`~/.local/bin/claude`) or Codex (`~/.local/bin/codex`) installed and signed in on the host, guarded Pi can ask them for help. Ask in plain words; Pi uses these commands:

```sh
claude-ask 'task'                      # analysis or plan, read-only on the project
claude-ask --research 'question'       # web research, no project access
codex-review                           # uncommitted changes, including untracked files
codex-review --base main               # or: --commit SHA
```

They send project content to Anthropic or OpenAI and use your quota. Nothing asks for confirmation, so any process inside Pi's sandbox can call them, and a Codex review can read and overwrite its own login file. Read the [bridge's limits](scripts/pi_guard/README.md#cloud-bridge) before using it. The installer always includes the bridge.

Claude deep research isn't bridged; [`pi_deep_research.py`](scripts/pi_deep_research.py) runs it on the host. The [architecture notes](architecture.md) describe the division of work.

## Evidence

On ten changes to a synthetic Phoenix application, Muse and Qwen4 each passed seven. Muse took 34 minutes in total and Qwen4 3 hours 18 minutes, with one attempt each and up to two retries.

- [Comparison report](results/head2head-v1/report.md), [rules](head2head.md) and [fixtures](retention/)
- [Guarded Pi checks](results/pi-guard-v1/README.md), [cloud bridge checks](results/pi-cloud-bridge-v1/README.md) and [isolation research](notes/research/2026-12-31-pi-isolation.md)
- [Benchmark history](benchmarks.md) and [research notes](research.md)

With Pi 1.12.0 installed and oMLX configured, this prints the saved scores without running a model or a patch:

```sh
python3 -B scripts/head2head.py score
```
