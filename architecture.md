# Pi coding workflow · architecture decision

**28 December 2026 · Installed 29 December, updated after head2head-v1.** Pi owns the task and implementation. Muse low is the default local model; Qwen4 high is the second attempt. Claude CLI and Codex CLI are independent, one-shot processes. Markdown files carry decisions across sessions.

## Guarded Pi on macOS · 31 December 2026

The [installed launcher](scripts/pi_guard/README.md) runs Pi and its children under Safehouse when started in a project under `~/Code`. It provides public HTTPS through a proxy and local inference through an authenticated relay. Mix projects get a disposable PostgreSQL cluster. Keep host database access blocked even if an alias or runtime setting overrides the private socket.

The [isolation review](notes/research/2026-12-31-pi-isolation.md) led to tests of [file and network access](results/safehouse-v1/README.md), [Phoenix](results/safehouse-phoenix-v1/README.md), [PostgreSQL](results/safehouse-postgres-v1/README.md) and [Muse's recovery from a denied read](results/pi-safe-v1/README.md). The [deployment checks](results/pi-guard-v1/README.md) covered the startup environments of two private projects, with Ecto tested on a synthetic project. We did not run the full private project suites.

## Who does what

| Work | Owner | Result |
|---|---|---|
| Coordinate, inspect files, implement and verify | Pi with Muse low | Working tree changes and checks |
| Research an unresolved question | Claude CLI | Report in `notes/research/` with sources and uncertainty |
| Plan a change when a plan is useful | Claude CLI | Report in `notes/plans/` with scope, constraints and acceptance checks |
| Reconsider a difficult implementation | Claude or Codex CLI, when the user authorizes | Markdown analysis Pi verifies |
| Review a stable diff | Codex CLI | Report in `notes/reviews/` with actionable findings and locations |
| Resume or change context | Pi | HANDOFF.md with current state and next action |

For routine work, start and finish in Pi. Since 31 December 2026 the guarded session reaches Claude and Codex through the [cloud bridge](scripts/pi_guard/README.md#cloud-bridge), with `claude-ask` and `codex-review`; their credentials and binaries are not available to Pi directly. Run deep research separately on the host. ([Checks](results/pi-cloud-bridge-v1/README.md).) Search existing notes first and create the relevant directory on demand. Check that the report belongs to the current task and revision. If a command fails, surface the failure and ignore stale output. Only send private project material to cloud tools with authorization.

Since 31 December 2026, Pi defaults to `YYYY-MM-DD-concise-topic-title.md` using the local creation date. Reuse the title for related notes and link them with relative paths. Keep filenames when editing and add a numeric suffix for new reports if needed. User and project paths take precedence. For unfinished work spanning sessions, a temporary handoff can link the active notes.

The local session remains responsible for reconciling advice with current code and user requirements. Keep one writer on the working tree. A reviewer reports findings. Pi checks them, makes accepted corrections and reruns relevant tests. No custom extension, router, permanent worker, parallel subagent or mandatory cloud stage is required. The earlier slash commands are optional vocabulary, not installed commands.

## Local model policy

Default: oMLX alias muse, low effort. Second local attempt: qwen4, high effort with thinking enabled. Both advertise 131,072 context tokens and 32,768 output, with compaction reserving 49,152 and keeping 20,000. The two do not fit in memory together; switching with /model keeps the history and oMLX swaps them. No oMLX setting was changed.

Basis ([head2head-v1](results/head2head-v1/report.md)): 7/10 complex tasks each, Muse in 34 minutes against 198. Qwen4 passed two of Muse's three failures. It showed no speed advantage on small tasks, so it has no separate quick-task role, and an orchestrator plus implementer split is not used: every handover would swap models.

When Muse fails, verify the failing case, then retry once with Qwen4 in a fresh session. If that fails, offer Claude or Codex.

Compaction · updated 31 December 2026: Pi compacts above 81,920 tokens. The earlier 24,000 reserve, which [head2head-v1](head2head.md) used, let a session grow to about 107,000 before compacting. The larger reserve was chosen because of the cold prefill times below. It is a practical judgment: no run compared the two values on patch quality.

A full 128k context was answered correctly by both in one probe each. Cold prefill at that size takes about 2 minutes on Qwen4 and 12 on Muse, so keep sessions coherent and compact or restart before they grow that large. Answer quality at that size is untested.

## Memory and recovery

Keep stable project conventions in AGENTS.md. If a long change needs HANDOFF.md, remove it when the work is complete and preserve lasting decisions in the relevant documentation. Record the goal, active constraints, superseded decisions, relevant files and signatures, checks run and next action. Omit raw logs and speculative reasoning. Treat current user instructions and checked-out files as authoritative.

Continue a coherent session. Use native compaction for space. If Pi repeats a disproved fix, cites an obsolete API or loses a requirement, verify the current files and failing case first. If confusion persists, start a clean session with a verified handoff and reread the relevant source. Switching models in the same session retains the history.

## Basis and limits

[Benchmarks](benchmarks.md) support the effort choices and show both models handling directed reads and manual compaction. They do not establish the cause of the original drift, a universal reset threshold, or production patch success rates. The division of cloud work is a user preference. Revisit it only if practical work exposes a problem.

[Setup plan](plan.md) · [Research](research.md) · [Superseded proposal](archive/architecture-revision-3.md)

## Native CLI checks · 31 December 2026

Pi’s global instructions now use restricted Claude plan mode with Read, Glob and Grep. Ask for the complete plan on stdout because Claude cannot save it with these tools. Use Codex native review with a read-only sandbox and an explicit Git target. Check untracked files before authorizing the scope. Only the uncommitted target was tested.

In the first check, Claude reported that /deep-research was unavailable in the restricted session despite exit zero. Do not silently substitute search when deep research was requested. See [smoke results](results/native-modes-v1/README.md).

### Pro workflow opt-in · 31 December 2026

[Startup controls](results/research-startup-v1/README.md) and [runtime evidence](results/research-trace-v1/README.md) supersede the initial availability finding. Keep routine research lightweight. For explicit deep research on authorized public questions the host workflow uses [the helper](scripts/pi_deep_research.py), installed at `~/.pi/agent/bin/pi_deep_research.py`. It enables workflows per call via `--settings '{"enableWorkflows":true}'` and retains restricted mode. The [installed helper check](results/research-helper-v1/report.md) succeeded with Claude's global opt-in unchanged. Verify claims from primary sources and report any failure without substituting ordinary search.
