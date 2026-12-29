# Pi coding workflow · architecture decision

**28 December 2026 · Installed 29 December, updated after head2head-v1.** Pi owns the task and implementation. Muse low is the default local model; Qwen4 high is the second attempt. Claude CLI and Codex CLI are independent, one-shot processes. Markdown files carry decisions across sessions.

## Who does what

| Work | Owner | Result |
|---|---|---|
| Coordinate, inspect files, implement and verify | Pi with Muse low | Working tree changes and checks |
| Research an unresolved question | Claude CLI | research.md with sources and uncertainty |
| Plan a change when a plan is useful | Claude CLI | plan.md with scope, constraints and acceptance checks |
| Reconsider a difficult implementation | Claude or Codex CLI, when the user authorizes | Markdown analysis Pi verifies |
| Review a stable diff | Codex CLI | review.md with actionable findings and locations |
| Resume or change context | Pi | HANDOFF.md with current state and next action |

For routine work, start and finish in Pi. When asked for research, planning or review, Pi can invoke the corresponding CLI through its existing shell tool, specify the task and output path, wait for exit and read the resulting file. The user can also run the CLI independently. Use a task-specific directory when project files of the same name already exist. Check that the report belongs to the current task and revision. If a command fails, surface the failure and ignore stale output. Only send private project material to cloud tools with authorization.

The local session remains responsible for reconciling advice with current code and user requirements. Keep one writer on the working tree. A reviewer reports findings. Pi checks them, makes accepted corrections and reruns relevant tests. No custom extension, router, permanent worker, parallel subagent or mandatory cloud stage is required. The earlier slash commands are optional vocabulary, not installed commands.

## Local model policy

Default: oMLX alias muse, low effort. Second local attempt: qwen4, high effort with thinking enabled. Both advertise 131,072 context tokens and 32,768 output, with compaction reserving 24,000 and keeping 20,000. The two do not fit in memory together; switching with /model keeps the history and oMLX swaps them. No oMLX setting was changed.

Basis ([head2head-v1](results/head2head-v1/report.md)): 7/10 complex tasks each, Muse in 34 minutes against 198. Qwen4 passed two of Muse's three failures. It showed no speed advantage on small tasks, so it has no separate quick-task role, and an orchestrator plus implementer split is not used: every handover would swap models.

When Muse fails, verify the failing case, then retry once with Qwen4 in a fresh session. If that fails, offer Claude or Codex.

A full 128k context was answered correctly by both in one probe each. Cold prefill at that size takes about 2 minutes on Qwen4 and 12 on Muse, so keep sessions coherent and compact or restart before they grow that large. Answer quality at that size is untested.

## Memory and recovery

Keep stable project conventions in AGENTS.md. For a long change, update HANDOFF.md when the decision or current state changes. Record the goal, active constraints, superseded decisions, relevant files and signatures, checks run and next action. Omit raw logs and speculative reasoning. Treat current user instructions and checked-out files as authoritative.

Continue a coherent session. Use native compaction for space. If Pi repeats a disproved fix, cites an obsolete API or loses a requirement, verify the current files and failing case first. If confusion persists, start a clean session with a verified handoff and reread the relevant source. Switching models in the same session retains the history.

## Basis and limits

[Benchmarks](benchmarks.md) support the effort choices and show both models handling directed reads and manual compaction. They do not establish the cause of the original drift, a universal reset threshold, or production patch success rates. The division of cloud work is a user preference. Revisit it only if practical work exposes a problem.

[Setup plan](plan.md) · [Research](research.md) · [Superseded proposal](archive/architecture-revision-3.md)
