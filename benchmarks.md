# Local benchmark record · 28 December 2026

## Historical exports

Recounted question-level correctness and completion tokens in the four JSON files in [historical exports](results/historical/). IDs are unique and question text matches across models within each suite. Times use exported time_s. No generated solution was executed or independently rejudged.

| Model | HumanEval | LiveCodeBench | Total | Seconds | Output tokens | Largest prompt |
|---|---:|---:|---:|---:|---:|---:|
| Qwen4 | 49/50 | 24/30 | 73/80 | 1158.8 | 64998 | 1011 |
| Muse | 45/50 | 29/30 | 74/80 | 21630 | 136384 | 1105 |

Muse gained abc308_b, 3298, 2878, 3613 and 3560. Both missed abc355_e. Qwen ended by length on 3298 and abc355_e. Muse ended by length on HumanEval 55, 59, 129 and 39. A longer budget might change outcomes. The exports report thinking off. Sampling, batch size, historical stalls and the supplied throughput table cannot be independently established from these files. The 18.7× elapsed ratio includes all recorded overhead. It is not a decode speed ratio. One net win gives little basis for routing.

## Synthetic protocol

Original context_bench.py retained unchanged. Its state transitions check out. At 95 the pro/basic pair changes from fast/slow to hold/hold only at C. Delays progress from [7,21,56,91] to [11,33,88,97] at B and [11,33,79,79] at D. D restores cedar_47. Original scoring accepts extra keys, duplicate keys, fences and some noninteger list members. Fixture counts are not tokens. Generated answers can reinforce facts or propagate mistakes. Original compact replays every change and can be skipped after overflow.

baseline.py uses the original generator and oracle. Fixed histories insert canonical correct JSON. Live histories insert actual content and share identical requests. The fixed branch supplies prior answers, so it tests updating more than unaided recall. Both models see identical fixed text at 0/100/205/410/740 cumulative fixtures. Compare actual rendered counts, never assume equal token lengths. Preflight via /v1/tokenize reserves 512 tokens within the smaller of reported and saved global limits. Length stops, exposed reasoning and count mismatches require inspection and stop live propagation. Report strict exact JSON separately from six field checks. A malformed nonempty answer stays in live history. Replay removes filler and assistant messages. Clean supplies a manually resolved specification. Neither measures Pi compaction.

Requests use temperature zero, thinking disabled, sequential models, unchanged server defaults otherwise. Preflight can load models. Wall time excludes preflight. Shared prefixes, fixed-first ordering, cache state and thermal drift confound latency. Inspect raw usage and logs before attributing differences. No cache flush. Single trajectories confound depth with update difficulty. Repeated fixtures are poor proxies for tool results.

## Status

No new inference measurements. Offline checks covered all five states, duplicate keys, booleans in integer lists, extra keys and mock checkpoint reuse. The first local attempt failed before discovery. See HANDOFF.md.

## Completed runs · supersedes the earlier status

Both sequential caffeinate runs finished. All 32 preflight counts matched API usage. Swap sampled every 15 seconds stayed at 526.56 MB. No inference errors. The 512-token cap I chose for the first run was too small for Muse. Exposed reasoning prevented live propagation in both initial runs. The second run used 1536 tokens and per-request effort, carrying visible content only. No permanent changes.

| Seven common requests | Strict exact | All six fields after fence removal | Length stops | Output tokens | Chat seconds |
|---|---:|---:|---:|---:|---:|
| Qwen4 flag only | 4 | 7 | 0 | 2629 | 64.8 |
| Muse flag only | 1 | 1 | 6 | 3578 | 164.8 |
| Qwen4 off | 3 | 4 | 0 | 580 | 37.8 |
| Muse low | 7 | 7 | 0 | 1860 | 124.3 |

Five fixed stages plus replay and clean. Times exclude preflight/model loading and four additional Qwen live requests. Prefix hits, load order and different tokenizers preclude cold-speed conclusions. Muse low used 212–345 tokens, below even the initial cap. The effort and budget changed together. No causal effect size follows.

Qwen off missed pro at 80 on turn zero (270 tokens). On live turns 1–4 it repeated slow/slow/slow/slow/hold/hold/hold/slow even after the rule changed. Other fields passed. Fixed turns 2–4 passed in full. Clean also missed routes and replay passed after fence removal. History content and formatting both changed. Errors precede long context and are consistent with self-reinforcement. Muse low produced canonical responses through the first four stages so live and fixed inputs coincided. Final prompts were 19983 Muse and 23416 fixed / 23496 live Qwen. No reliable window established.

See [per-request summary](results/summary.txt) and results/{baseline-v1,effort-v1}/MODEL/*.json. Rebuild with python3 -B scripts/summarize.py. Strict is exact parsed JSON, tolerant counts passing fields. No actual Pi compaction tested.

## Matched effort follow-up · 28 December 2026

[matched.py](scripts/matched.py) ran 37 sequential requests with temperature zero, 2,048 output tokens, template-aware preflight and no change to saved settings. Qwen4 ran first. The two models used different histories here, so compare efforts within each model. Chat time includes prefill and excludes tokenization and loading.

| Muse fixed prompts | Strict | Output | Reasoning | Cached input | Chat seconds |
|---|---:|---:|---:|---:|---:|
| Low | 7/7 | 1860 | 1286 | 39468 | 97.4 |
| Medium | 7/7 | 3259 | 2685 | 19022 | 185.2 |
| High | 7/7 | 5619 | 5066 | 37574 | 198.9 |

Same seven user histories as the initial fixed comparison, rotating effort order by stage. High needed 502–1093 tokens. Six responses exceeded 512, exactly the stages cut short earlier. This resolves the apparent 1/7 regression on these prompts. Low saved 67% of output tokens versus high. Medium had substantially fewer cache hits. Timings are observations, not isolated effort effects.

| Qwen4 visible-answer trajectory | Strict | After removing fences | Output | Reasoning | Chat seconds |
|---|---:|---:|---:|---:|---:|
| Low | 0/5 | 1/5 | 1191 | 686 | 42.1 |
| High | 0/5 | 5/5 | 1822 | 1317 | 51.6 |

Only visible assistant content was appended. Both reached 23,495 tokens. Low got the initial boundary right but then misclassified pro at size 94 in all four remaining turns. High cost 9.5 additional seconds across the five calls. Both fenced every output. Validate response shape separately from correctness.

### Does one wrong example cause the next error?

At the first update, use the same pretty-printed fenced prior response from the earlier off run. Change only the second route from hold to fast, correcting pro at 80. Compare next-turn semantic success for wrong / corrected history. Off failed / failed, low passed / failed, high passed / passed. The low corrected prompt duplicates its live turn 1 and is not independent evidence. The prior mistake alone is neither necessary nor sufficient for failure here. Cache state varied. No evidence identifies KV corruption, compaction or quantization as the cause.

### Phoenix review cross-check

[phoenix_probe.py](scripts/phoenix_probe.py) used one synthetic LiveView code review in three forms. Fresh included current modules and a superseded requirement. Stale added obsolete CI advice. Middle also placed unrelated tests on both sides of the revision (6,939 Muse or 7,937 Qwen tokens). The oracle requires the LiveView path, Orders.recent_ids/3, socket.assigns.org_id, paid status, limit two, tenant_reports and exact worker args. Paid tenant 7 rows tie at time 300, so descending ID yields [56,52]. This tests reading and simulation, not tool use or patch execution.

| Setting | Strict | Output | Chat seconds |
|---|---:|---:|---:|
| Qwen4 high | 3/3 | 1290 | 41.2 |
| Qwen4 low | 3/3 | 994 | 34.0 |
| Muse low | 3/3 | 1222 | 75.6 |
| Muse medium | 3/3 | 2432 | 114.4 |

All 49 new calls stopped normally and matched token preflight. Sampled free percentage bottomed at 14%. Swap ranged from 518.56 to 526.56 MB. No generated code ran. Model order and cache temperature were uncontrolled across suites. A single task with related variants cannot establish an agent success rate.

[Aggregates](results/comparison.txt) from python3 -B scripts/compare.py. [Per request](results/summary.txt) from python3 -B scripts/summarize.py. Raw requests, responses and memory samples in results/matched-v1 and results/phoenix-v1. Each combines a fixed settings profile with explicit request overrides. Use a fresh output directory if changing saved settings.

## Pi 1.12.0 · read tools and recovery · 28 December 2026

[Probe](scripts/pi_probe.py) and [scores](results/pi-1.12.0/score.txt). Exclude the interrupted 0.82.1 pilot. The current run used Pi RPC in disposable homes, built-in read only, MCP and extensions disabled. A temporary authenticated loopback relay recorded 22 streaming requests without changing their bodies. All 11 per model carried the intended template controls. Pi omitted temperature, unlike the direct zero-temperature tests. Each model read report.txt, revision.txt and archive.txt in order with no tool errors. The archive mixed stale advice with 155 unrelated tests. Each model generated its own session history.

History and compact branches started from copies of the same pre-question session for that model. Manual native compaction used 350 recent tokens and 4,096 reserved to force a small-scale test. Fresh received the original specification and revision with no archive or assistant history. The fresh handoff was supplied by the probe. Its construction time is excluded. Final answers required seven fields with no further reads.

| Model and branch | Prompt | Cached | Strict fields | Chat seconds |
|---|---:|---:|---:|---:|
| Qwen4 high · history | 6468 | 6258 | 7/7 | 3.9 |
| Qwen4 high · compact | 2337 | 0 | 7/7 | 45.6 |
| Qwen4 high · fresh | 1182 | 741 | 6/7 | 30.3 |
| Muse low · history | 6280 | 6105 | 7/7 | 12.4 |
| Muse low · compact | 2354 | 0 | 7/7 | 57.9 |
| Muse low · fresh | 1601 | 1194 | 7/7 | 10.8 |

Prompt and cache counts refer to the final call. Times sum relay durations, excluding the shared three reads and their answers (Qwen 30.5 s, Muse 41.4 s). Compact includes two native summaries per model, costing Qwen 35.9 s and Muse 43.4 s. Cache reuse heavily favored history. The single follow-up cannot establish amortized cost. Qwen fresh named ShopWeb.ReportLive.handle_event/3 instead of Orders.recent_ids/3. The question only specified api (Module.function/arity), leaving handler versus query ambiguous. Keep the mismatch in the strict score. No evidence of forgotten tenant scope or queue.

All calls stopped normally or requested tools. Sampled free percentage reached 16% minimum and swap ranged from 664.25 to 767.88 MB. No generated program was executed. This is one short, directed read task. It does not test automatic compaction thresholds, tool choice among write tools, patch correctness, repeated compaction or maximum reliable context.

## Longer Pi trajectories · 28 December 2026

Pi 1.12.0, disposable profiles, Qwen4 high then Muse low, read only. [Fixtures](scripts/long_cases.py) and [runner](scripts/pi_probe.py) with --long. Seven reads per trajectory included three revisions and three obsolete CI logs with 525 unrelated tests. Orders required inclusive ascending amounts and descending ID ties (56, 52). Refunds required exclusive descending amounts and ascending ID ties (57, 58). The last read was stale in orders and authoritative in refunds. Both questions named the required Ecto query explicitly.

All 28 expected read results reached the model in full. All 12 answers passed exact JSON checks, including nested worker arguments. All 76 requests had the expected model and effort, reported normal stops or tool calls and fit the configured context with output allowance. Sampled swap stayed at 767.88 MB and free percentage reached 14% minimum.

| Model and case | History prompt | Reads plus history answer (s) | History answer alone (s) | Compact plus answer (s) | Prepared handoff answer (s) |
|---|---:|---:|---:|---:|---:|
| Qwen4 orders | 18711 | 78.2 | 29.4 | 70.8 | 7.3 |
| Qwen4 refunds | 17949 | 69.7 | 31.4 | 73.8 | 21.8 |
| Muse orders | 15978 | 112.7 | 15.2 | 74.4 | 11.6 |
| Muse refunds | 15941 | 105.7 | 15.8 | 88.9 | 10.1 |

Times sum streaming relay durations before rounding. The last three columns compare alternative continuations. Manual compaction used 1,800 recent and 4,096 reserved tokens and two summary calls per case. History reused over 98% of final input. Fresh used a manually resolved specification without the computed IDs and excludes preparing it. These are paired branches of two related synthetic cases. They do not establish a maximum reliable window, a causal speed advantage or the safety of automatic compaction. No generated code ran. Reproduce [scores](results/pi-long-v1/score.txt) offline with python3 -B scripts/long_score.py.

## Muse retention experiment · 29 December 2026

[Protocol](muse-retention-test.md) · [raw evidence](results/muse-retention-v1/) · [quality notes](results/muse-retention-v1/quality.md). Ten synthetic Phoenix/Ecto/Oban tasks, 31 attempts, 6.4 hours of attempt time. Qwen4 high ran all ten (A). Its failures got a fresh retry (B), an inspect-first retry (C) and one Muse low attempt (M).

| Arm | Passed (frozen rule) | Mean time per attempt |
|---|---:|---:|
| A Qwen4 first | 3/10 | 785 s |
| B Qwen4 retry | 0/7 | 1449 s |
| C Qwen4 inspect first | 3/7 | 482 s |
| M Muse low | 5/7 | 222 s |

| Reading | Muse-only | Qwen-only | Rule outcome |
|---|---|---|---|
| Frozen rule (a length stop fails the attempt) | t01, t05, t08 | t04 | Keep Muse |
| Sensitivity, added after results were visible: final code passes all tests | t05 | none | Remove Muse |

The frozen verdict is Keep. It is not robust: it depends on the 8,192 output cap chosen for this test. Qwen4 hit that cap often. In t05 all three Qwen4 arms ended with no code changes. By final code, Qwen4's first attempt passed 6/10 (A failures: t01, t05, t06, t10) and nobody solved t10. A larger cap would also change behaviour, so the sensitivity reading does not predict a rerun. Failures, visible / hidden-only / code correct but truncated: A 2/2/3 of 7, B 2/3/2 of 7, C 2/1/1 of 4, M 1/1/0 of 2.

Limits: macOS sandbox-exec rather than a VM, synthetic tasks, no real past failures, one Muse attempt per task, small cross-file context (32k), oMLX saved sampling. No claim about statistical certainty, overall model superiority or cloud tools.

## Rerun with the installed output budget · 29 December 2026

[Protocol](muse-retention-v2-cap.md) · [evidence](results/muse-retention-v2-cap/) · [quality](results/muse-retention-v2-cap/quality.md). Qwen4 high, context 131,072, up to 32,768 output tokens. Four tasks, 10 attempts, 4.7 hours. Muse results are from v1.

| Task | Qwen4 A | Qwen4 B | Qwen4 C | Muse v1 |
|---|---|---|---|---|
| t01 pagination | pass, 50 min | - | - | pass, 4 min |
| t05 export | fail | pass, 16 min | fail | pass, 3 min |
| t06 wallets | fail | pass, 23 min | pass, 6 min | pass, 3 min |
| t10 currency | fail | fail | fail | fail |

Decision rule fixed before the run: Muse-only none, Qwen-only none. **Remove Muse from the active setup.**

Caveats. The result depends on Qwen4 getting up to three attempts: on the first attempt alone it failed t05 and t06, which Muse passed once. t05 passed in one of three. Qwen4 was about 2 to 16 times slower than Muse on these tasks. A 32,768 output cap was still hit in three attempts. One run attempt per cell, four tasks chosen after seeing v1. Failures: 4 hidden-only, 2 visible. Prompts grew to about 103,000 tokens.

## Head to head · 29 December 2026

Supersedes the removal of Muse. Ten complex and three small tasks, one attempt per model, rules fixed beforehand. Complex: 7/10 each; Muse 34 min, Qwen4 198 min. Small: Muse 3/3, Qwen4 2/3, same median. Muse is the default. Details, quality and limits: [report](results/head2head-v1/report.md).
