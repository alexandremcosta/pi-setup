# Local coding workflow evaluation

Start with [HANDOFF.md](HANDOFF.md). The architecture is installed (29 December 2026): Muse low by default, Qwen4 high as second attempt. Read [benchmarks.md](benchmarks.md) for measured results and limitations, [research.md](research.md) for sources, [architecture.md](architecture.md) for the selected design and [plan.md](plan.md) for the installed setup and open items.

## Scope

- Do not start new experiments before discussing them with Alex. Prefer a small experiment that separates competing explanations. Favor Elixir, Phoenix, LiveView, Ecto, PostgreSQL and Oban.
- Keep private code local. Use synthetic fixtures with local oMLX on 127.0.0.1:8000. Never execute generated programs unsandboxed; Alex approved macOS sandbox-exec (scripts/retention_sandbox.py) on 28 December 2026 in place of a VM. Do not expose keys in logs, output or version control.
- Preserve user profiles and original evidence. Obtain approval for permanent oMLX changes or system memory limits. Use a disposable Pi home and allow only the tools needed by the experiment.
- Run from the repository root. Use caffeinate -i, one model at a time, and monitor pressure, swap and inference errors. Check the active Pi version, model identity, request parameters, rendered tokens, cache reuse and finish reasons. A saved effort setting alone does not verify runtime behavior.
- Inspect completed checkpoints before resuming. Keep different versions and changed protocols in distinct results directories. Preserve partial attempts. Never pool repeated prompts as independent tasks.

## Recording results

Keep executable probes and scorers in scripts/ and raw evidence under results/. Retain scripts/context_bench.py unchanged as the original benchmark. Distinguish exact output format, semantic errors, ambiguous questions, tool failures and truncation. Include loading, cache and summary costs when interpreting timings. Update HANDOFF.md with the current decision, outstanding uncertainty and next discriminating test. Keep earlier conclusions dated when superseded.
