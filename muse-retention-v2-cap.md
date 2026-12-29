# Muse retention, rerun with a larger output budget (v2)

Prepared 29 December 2026. **Completed 29 December: remove Muse.** Written after the v1 results were known; it tests whether the 8,192 output cap caused v1's verdict. [v1 protocol](muse-retention-test.md) and evidence stay unchanged.

- Tasks: t01, t05, t06, t10, the ones Qwen4's first v1 attempt did not solve by final code. Same prompts, tests, sandbox, sampling and repair turns.
- Qwen4 high: A on all four; B (fresh retry) and C (inspect first) only where A fails. Muse is not rerun: none of its v1 attempts hit the cap.
- Changes from v1, matching the installed profile: context 131,072 instead of 32,768; up to 32,768 output tokens (Pi clamps to the room left); compaction reserve 24,000 and keep 20,000.
- Pass: complete suites on the final code, no protected change, the last turn settled, no call limit. A length stop is recorded but does not fail the attempt. The v1-rule verdict is also stored per attempt.
- Decision, fixed now: on tasks where the v2 A attempt fails, Muse-only = v1 Muse passed and B and C fail; Qwen-only = B or C passes and v1 Muse failed. Keep Muse only with at least 2 Muse-only and more than Qwen-only. Otherwise remove it from the active setup; deleting weights needs separate confirmation. An incomplete run decides nothing.
- Limits: Muse results come from the earlier run and compaction setting; one rerun on four tasks, chosen after seeing results.

Run: `caffeinate -i python3 -B scripts/cap_rerun.py main` (resumable). Results: results/muse-retention-v2-cap/. Progress: retention/progress.log.
