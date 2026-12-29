# head2head-v1 · Muse low vs Qwen4 high · 29 December 2026

Rules fixed before the run in [head2head.md](../../head2head.md). Finished 15:37. Score: `python3 -B scripts/head2head.py score`.

**Decision: Muse is the default. Qwen4 stays installed as the second local attempt.**

| | Muse low | Qwen4 high |
|---|---:|---:|
| Complex tasks passed (of 10) | 7 | 7 |
| Passed on the first turn | 3 | 5 |
| Total time, complex | 34 min | 198 min |
| Median time, complex | 3.6 min | 16 min |
| Quality good / fair / poor, complex | 3 / 7 / 0 | 4 / 5 / 1 |
| Small tasks passed (of 3) | 3 | 2 |
| Median time, small | 34 s | 34 s |

Pass counts tie, so the pre-set tiebreak applies: less total time unless it has two more poor patches. Muse.

Paired, complex: both pass t02 t04 t07 t08 t09; Muse only t05 t06; Qwen4 only t01 t03; neither t10. Union 9/10.

Small tasks: no quick-model role for Qwen4. Same median time, one failure.

Muse at 128,228 prompt tokens: correct, 12 minutes cold prefill (179 tok/s), lowest free memory 16%, swap unchanged.

Model switching in one Pi RPC session (muse, qwen4, muse): history kept, oMLX evicted the other model, 7 to 16 s for a short reply.

## Quality notes

Qwen4: t05 discards the result of its admin check (`unless ..., do: {:error, :forbidden}`), so any user can export. s2 normalizes atom keys only, so string-keyed form params are not cleaned, though tests pass. t10 and t08 are long but documented; t01 and t02 are over-built.
Muse: shorter patches, fewer docs; t08 left a stray reasoning comment, duplicates context logic and has unused aliases; t09 subscribes without a connected? guard.

## Limits

One attempt per cell; synthetic tasks; three small tasks are thin. Qwen4 t01 t05 t06 t10 come from the v2 run (same settings). Grading was only partly blind: I had seen those four before and the two styles are recognizable. After unblinding I found that my "good" for Qwen4 s3 was wrong (terminal? is false for terminal states); small-task quality does not enter the rules.
