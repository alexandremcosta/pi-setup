# Guarded Pi on Alex’s Mac

Start a new shell, change to the specific project folder under ~/Code and run `pi`. The folder where you start is the boundary. Run `pi --guard-check` there to check the sandbox and services. In Pi, ask it to run `pi-help` for the [startup guide](guide.md). Muse low is the default and Qwen4 high remains available via /model.

- [Launcher](launch.py) renders Safehouse 0.14.0 against an empty home and appends the policy before starting Pi. Children inherit that sandbox. System tools and installed runtimes have read access. The project, scratch directory and per-project caches and sessions are writable. Sessions and caches live in ~/.local/share/pi-guard-data under a hash of the resolved working directory. Use a new session if you rename the directory. Older host sessions are outside this environment.
- [Gateways](gateway.py) run only while Pi is active. The chat relay keeps the oMLX key on the host and accepts streaming text requests for Muse and Qwen4. The public web proxy allows CONNECT to public IPv4 destinations on port 443. Use curl with HTTPS. Clients that ignore proxy settings, direct SSH, plain HTTP and LAN services may fail. Native host cloud credentials, extensions, MCP and skills are not loaded into Pi's sandbox. Claude and Codex are reached through the [cloud bridge](#cloud-bridge). The host's global cloud instructions do not apply here.
- In a Mix project, a temporary PostgreSQL 18 cluster starts with a private socket. Only the app role may log in after bootstrap. It can create databases. Use MIX_ENV=test mix ecto.create and MIX_ENV=test mix ecto.migrate if needed. [Mix](mix) loads [overrides](local.exs) for common tasks. Project runtime config, aliases, custom repos and umbrella layouts can override or bypass these settings. Access to the host database remains blocked. Never solve a config problem by opening host port 5432. Use the assigned PORT for Phoenix. Closing Pi discards the cluster.
- Readable project data can still leave over public HTTPS. Keep secrets outside the checkout. Only root .env and .env.local get specific file exclusions. Review edits, build outputs and hooks before running them on the host. Warnings about denied ancestor AGENTS.md files are expected. This is native process isolation, not a VM. Network checks cover representative routes. They do not prove every IPC or OS service safe.

## Cloud bridge

`claude-ask 'task'`, `claude-ask --research 'question'` and `codex-review [--base B | --commit SHA]` run inside guarded Pi. [ask.py](ask.py) sends the request to [cloud.py](cloud.py), which runs the real CLI on the host under a second Seatbelt policy and returns its report.

- Claude runs with `--restricted`: Read, Glob and Grep in plan mode, or WebSearch and WebFetch in an empty directory. It ignores project settings and hooks.
- Codex runs `exec review` with its own sandbox off, because Seatbelt cannot nest. The outer policy is its only sandbox. Only your model and effort settings are copied from `~/.codex/config.toml`.
- Both can read the project except root `.env` and `.env.local`, cannot write to it, and reach the network only through the public HTTPS proxy.
- **Any process in Pi's sandbox can call the bridge**, including tests and dependencies. They can send project content to these two vendors and use your quota. "Only when the user asks" is an instruction to the model, not an enforced rule. There is no per-call confirmation.
- **A Codex review can read and overwrite `~/.codex/auth.json`**, and can reach public HTTPS. A prompt injection in reviewed code could abuse that. Claude can read the macOS keychain files but has no command tool.
- One cloud task runs at a time, for up to 30 minutes. Deep research is not bridged. Sign in on the host (`claude auth login`, `codex login`).

Check the boundary after changes with `python3 scripts/pi_guard/cloud_check.py ~/.local/share/pi-guard` from the repo root. It starts one Claude task and cancels it.

## Installation and rollback

Installed via [install.sh](install.sh) with the checksum-pinned [release script](https://github.com/eugene1g/agent-safehouse/releases/download/v0.14.0/safehouse.sh). The installed files are independent copies. The installer refuses to replace an existing launcher. On this machine the first-install command from this repo is `sh scripts/pi_guard/install.sh /path/to/safehouse.sh`. Confirm `command -v pi` resolves to ~/.local/bin/pi. The Homebrew binary remains unguarded, including callers that hardcode its absolute path. Existing sessions must be restarted.

To revert, confirm the link points to ~/.local/share/pi-guard/launch.py, rename only that link with `mv -i ~/.local/bin/pi ~/.local/bin/pi-guard-disabled`, then open a fresh shell. This restores unguarded Pi. Original Pi and oMLX profiles and host PostgreSQL settings were not modified.
