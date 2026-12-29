# Current state · 28 December 2026

Finished 49 additional requests under caffeinate. See benchmarks.md matched follow-up, results/comparison.txt and results/summary.txt. No running benchmark, no permanent changes. Prior launch blockers and pending effort comparisons below are historical. Do not repeat completed calls.

Trial Qwen4 high (explicit thinking true) as primary and Muse low as optional. Muse high recovered to 7/7 after increasing the output allowance. Qwen high passed five live turns semantically but fenced every answer. All four tested profiles passed the three Phoenix variants. No reliable context threshold established.

Next priority is an isolated Pi tool-use comparison. Verify actual provider and effort propagation before inference. The observed loopback models.json entry listed other models. Keep private source local and never run generated code on the host. Use plan.md for the validation gate. No architecture implementation yet.

## Previous session notes

### Resume local validation · 28 December 2026

**Completed update** Both runs finished after on-request approval. Earlier access blocker below is historical. Do not repeat completed requests. Read benchmarks.md final section and results/summary.txt. Saved settings untouched. Explicit Qwen off works but propagated incorrect routes. Muse low passed all seven. Next compare Qwen low and saved effort on live histories, then vary just the prior incorrect route at fixed formatting. No reliable context threshold or Pi result yet. Follow-up invocation used USE_LOCAL_OMLX_KEY=1 caffeinate -i python3 -Bu baseline.py --effort-test.

## Historical launch notes

Read benchmarks.md and the dated research.md audit. No architecture implementation or settings changes. Original exports and context_bench.py intact. baseline.py is the audited companion. No inference yet. Managed sandbox denied TCP loopback, Rex socket and swap sysctl. See results/baseline-v1/attempt.log and memory.log. This does not establish server downtime.

From this directory in an authorized local terminal run

    caffeinate -i python3 -Bu baseline.py 2>&1 | tee -a results/baseline-v1/run.log

If prompted enter the local API key privately in Terminal. Never paste it into chat. Monitor memory.log and ~/.omlx/logs/server.log during execution. Check model IDs, runtime switches, cache hits, swap growth and pressure. Interrupt on sustained critical pressure. Rerun the same command after transient failures. Atomic request-hashed files reuse completed responses including invalid ones. Do not run concurrent copies. Use a new results directory for changed settings or independent repetitions.

Compare fixed versus live at first divergence, replay versus clean, actual counts versus usage and finish reasons. If a failure appears, repeat the same final task with only filler length and fact position varied. Otherwise prioritize a synthetic Phoenix/Ecto signature change with stale tool results in direct API and native Pi, then compare Pi compaction with a checked fresh handoff. Never execute generated code on the host. Defer 64K pending effective limit verification and approval for any needed configuration change. No private code to cloud.
