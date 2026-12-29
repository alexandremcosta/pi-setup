# Keep or delete Muse · final test design · 28 December 2026

Status: designed, not built or run.

## Question
When Qwen4 high fails a hard Elixir task, does Muse solve it more often than simply retrying Qwen4?
Muse costs about 18 GB (16 GB model + 1.7 GB drafter).

## Tasks
10 synthetic Phoenix/Ecto/Oban tasks, each a small multi-file repo with a failing visible test and hidden ExUnit tests.

1. Tenant-scoped LiveView filtering with stream updates
2. Keyset pagination with timestamp ties
3. Idempotent Oban worker under retry after partial success
4. Oban uniqueness across args, states and period
5. Ecto.Multi balance transfer under concurrency (locking)
6. Expand/backfill/contract migration with old code still writing
7. Context API change propagated across 5+ files
8. Duplicate PubSub subscription and stale assigns on handle_params
9. GenServer call timeout and late reply under supervision
10. Recursive CTE or window-function report with edge cases

Before any model run: every task fails on the starting tree, passes with a reference solution, and gives the same result three times.
Tasks resembling past real failures replace items above.

## Setup
- Pi 1.12.0, oMLX, disposable Pi home, fresh session per attempt, one model at a time, caffeinate -i.
- Tools: read, edit, write. No shell for the model.
- Both models: high effort, 32,768 context, 8,192 output per call. Muse high in Pi is untested: pilot one call first and check the rendered request.
- Each attempt: one implementation turn, then at most one repair turn with the visible test output.
- Patched code and tests run only in an isolated VM or container without network, never on the host.
- Time cap per attempt: Qwen4 15 min, Muse 30 min. Timeout or length stop is a failure, recorded separately.

## Procedure
1. Qwen4 attempts all 10 tasks (A).
2. Only for tasks A fails, from the clean tree:
   - Qwen4 retries twice (B, C), matching Muse's time budget
   - Muse attempts once (M)
   Alternate which model goes first between tasks.
3. Score with hidden tests. Infrastructure errors are rerun, not counted.

## Decision (fixed before running)
Rescue = hidden tests all pass on a task A failed. Muse-only = M passes, B and C both fail.

| Result | Action |
|---|---|
| Muse-only on 2 or more tasks, and more than Qwen-only | Keep Muse |
| Anything else | Delete Muse |
| A fails fewer than 3 tasks | Delete Muse: rescues are rarely needed at this difficulty |

Report time per rescue alongside the counts. This is a practical decision rule, not a statistical claim: one Muse attempt per task.

## Prerequisites
- An isolated runner with Elixir and PostgreSQL. None found (docker, podman, orb, tart, container). Installing one needs approval and disk space; 22 GB is free.
- Store evidence in results/muse-retention-v1/.
