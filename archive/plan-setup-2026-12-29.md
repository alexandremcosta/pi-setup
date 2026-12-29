# Initial Pi setup plan

**Implemented on 29 December 2026.** Steps below are done; open items are at the end. See [architecture.md](../architecture.md) for the operating model and [benchmarks.md](../benchmarks.md) for measurements.

## When implementation is requested

1. Back up the active Pi settings and provider configuration. Check the installed version and the local oMLX endpoint. Preserve unrelated credentials and sessions.
2. Add the two tested local models through the native provider configuration. Use qwen4 with high effort and thinking enabled as the default, and muse with low effort as the explicit alternative. Keep keys outside project files. Leave oMLX defaults unchanged.
3. Record the short operating instructions in the intended project or personal Pi instructions. Pi coordinates the task. Claude CLI writes research or a plan when requested. Codex CLI writes a review when requested. Each exits after its report. Pi reads the file and continues.
4. Check the active profile with a harmless local read. Confirm the intended provider, effort and actual tool response. Confirm that the native model selector can switch back to Qwen4. Restore the backup if startup or existing profiles break.

## Completion criterion

The user can start Pi on Qwen4, choose Muse deliberately, and resume work from Markdown. No additional benchmark, container installation, CLI adapter or cloud smoke test blocks setup. Use real task outcomes to decide whether more work is worthwhile. If generated code is evaluated later, use appropriate isolation.

[Earlier experimental plan](../archive/plan-before-decision.md)

## Done and open · 29 December 2026
Done: ~/.pi/agent backed up to ~/.pi/agent.backup-2026-12-29; auth.json and sessions kept; old packages, MCP config and basert provider removed; qwen4 high default and muse low configured; API key read from oMLX settings at request time; instructions in ~/.pi/agent/AGENTS.md; wire check confirmed model, effort and a file read for both.

Rollback: `mv ~/.pi/agent ~/.pi/agent.new && cp -a ~/.pi/agent.backup-2026-12-29 ~/.pi/agent`

Open, to discuss with Alex: a shorter rerun with a larger output budget (Qwen4 high on t01, t05, t06, t10, new results directory); context window size; whether to delete Muse weights (needs explicit confirmation).

## Update after the rerun · 29 December 2026
Muse removed from ~/.pi/agent (models.json, settings.json). Only open decision: delete its weights and drafter (about 18 GB), which needs explicit confirmation. To restore Muse, add model id `muse` back to models.json as it appears in scripts/retention_run.py's provider, with effort low.

## Update after head2head-v1 · 29 December 2026
Supersedes the removal above. Both models installed: muse low default, qwen4 high second attempt, both 131072 context. Switching in one session verified. No weights to delete. See [report](../results/head2head-v1/report.md).
