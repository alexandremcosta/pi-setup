# Keep or delete Muse · muse-retention-v1 protocol

Status: **FROZEN 28 December 2026**, hashes in `results/muse-retention-v1/frozen.json`. Pilot: Muse low, Muse high and Qwen4 high all passed; Muse low took 102 s and high 365 s with no quality advantage, so M uses **low**. Original design: [archive](archive/muse-retention-test-original-2026-12-28.md). 28 December 2026.

## Question
When Qwen4 high fails a hard Elixir task, does one Muse attempt solve it more often than two further Qwen4 attempts? The answer decides whether Muse keeps about 18 GiB and a place in the setup. This measures fallback value, not which model is better in general.

## Tasks
Ten synthetic multi-file tasks on one Phoenix/Ecto/Oban application of about 35 files: [retention/base](retention/base), [retention/tasks](retention/tasks).

| Group | Tasks |
|---|---|
| Algorithmic | t01 keyset pagination, t02 expiry-based lot picking, t03 proration and partial refunds |
| Framework | t04 live filtered LiveView, t05 idempotent Oban export, t06 concurrent wallet transfers |
| Cross-module | t07 order cancellation, t08 returns, t09 product archiving, t10 expand/backfill migration |

t07 to t10 require conventions and invariants documented across many modules. p0 (coupons) is the pilot and is never scored. Prompts state the business rules; the file list is given to every model. Validation: each starting tree fails visible and hidden tests, each reference passes three times on fresh database clusters (`results/muse-retention-v1/validation/`). No past real failures were available to reproduce.

## Arms
- A: Qwen4 high, all ten tasks.
- On A failures only, each from a clean tree and fresh session: B Qwen4 high retry; C Qwen4 high told to inspect dependencies and invariants first; M one Muse attempt.
- Order alternates across failed tasks: B, C, M then M, B, C.
- One Muse effort, chosen on the pilot (low or high): correctness, then code quality, then elapsed time.

## Attempt
- Pi 1.12.0, oMLX 0.8.10.dev1 on loopback, models unloaded before every attempt, one at a time, caffeinate.
- Tools read, edit, write. Context 32,768, up to 8,192 output tokens per call, compaction reserve 9,000, keep 8,000. No temperature sent by Pi: oMLX saved sampling applies (temperature 1, top_p 0.95, top_k 20 Qwen4, 64 Muse), the same as ordinary use. Retries are identical requests apart from sampling and C's added sentence.
- One implementation turn and up to two repair turns. After each turn the harness runs the visible and regression tests and returns the last 5,000 characters on failure.
- **No time cap** (amendment 1, 28 December, Alex's request, after t01 to t03 A had finished; none had reached the old caps of 15 and 30 minutes; t04 A was restarted). Only runaway guards remain: 200 model calls per attempt and 240 s per test run. The attempt clock starts when the first prompt is sent and stops after the last visible test run. It includes model load, inference, tool calls and visible tests. Workspace setup and hidden grading are excluded.

## Isolation
macOS `sandbox-exec`, deny by default ([profile](scripts/retention_sandbox.py)), approved by Alex on 28 December instead of the earlier VM/container requirement (disk space). It shares the kernel and Apple has deprecated it. Pi can reach only its scratch directory, system toolchains and the harness relay port. Tests and PostgreSQL run sandboxed with no TCP and a fresh cluster per run. The relay alone holds the oMLX key. Elixir dependencies were fetched and compiled before isolation. Hidden tests and references are never copied into an attempt's workspace; they are added to a separate grading tree afterwards.

## Grading
Pass = complete visible, regression and hidden suites pass with the reference test count, on the model's lib/ and priv/ over pristine tests and config, with no change to protected files, no call-limit hit and no length stop. Categories recorded: visible failure, hidden-only failure, timeout, truncation, overflow, prohibited change, no change; malformed tool calls are counted as tool errors. Infrastructure faults (non-200 from oMLX other than overflow, Pi exit, PostgreSQL not starting, interrupted harness) are rerun up to twice and the discarded evidence is kept.

## Decision, fixed before scored runs
On tasks A failed: Muse-only = M passes and both B and C fail. Qwen-only = B or C passes and M fails.

| Result | Action |
|---|---|
| At least 2 Muse-only, and more Muse-only than Qwen-only | Keep Muse |
| Anything else | Remove Muse from the active setup; deleting files needs separate confirmation |

This replaces the earlier "A fails fewer than 3" row: with exactly two A failures, two Muse-only rescues keep Muse. An incomplete or invalid run decides nothing. A single unique win is reported without moving the threshold.

## Code quality review (added 28 December at Alex's request, before any scored run)
Claude reads every generated patch and judges idiomatic Elixir/OTP, known antipatterns, simplicity, performance (N+1 and unbounded queries, needless reloads, lock scope), and correctness hazards the tests miss (races, tenant scoping, events inside transactions). Grades: **good** (merge as is or with nits), **fair** (merge after small changes), **poor** (would be rejected or rewritten). Patches are reviewed with model and arm hidden as far as practical. This is one reviewer's judgement, not a measurement.

Effect: the pass/fail results above are unchanged, but a Muse-only or Qwen-only rescue graded poor does not count in the decision. The pilot effort choice is correctness, then quality, then time. Muse runs only where Qwen4 failed, so quality comparisons between models cover those tasks and the pilot only.

## Run
    caffeinate -i python3 -B scripts/retention_run.py pilot
    caffeinate -i python3 -B scripts/retention_run.py main    # resumable
    python3 -B scripts/retention_score.py
Progress: retention/progress.log.
