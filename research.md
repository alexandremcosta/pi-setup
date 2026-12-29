# Local coding agents in Pi

## Local verification · 28 December 2026

The active Pi binary belongs to the global npm package @earendil-works/pi-coding-agent under Homebrew’s Node prefix. Verified version 1.12.0 after upgrade. The local package docs/models-configuration.md and docs/rpc-commands.md describe the provider and RPC controls. A temporary openai-completions provider used thinkingFormat chat-template with thinking.effort mapped to reasoning_effort and explicit enable_thinking true for Qwen. Captures confirmed this on summary calls too. Pi omitted temperature. No custom routing extension was needed for these tests. See [Pi results](benchmarks.md#pi-1120--read-tools-and-recovery--28-december-2026) and [request evidence](results/pi-1.12.0/).

## Original research brief

**Research brief · 26 December 2026 · Alexandre’s M5 MacBook Air, 32 GB unified memory**

**Question.** Can Pi coordinate Claude Code for research and planning, Muse for demanding implementation, Qwen4 for bounded tasks and Codex for independent review, with local routing and Markdown handoffs?

**Finding.** The components support that division of work. The strongest new evidence is Pi’s built-in support for classifier models and virtual models. A separate Jev subscription is unnecessary. The unresolved question is whether Muse improves the time to a correct patch enough to justify loading it. No public benchmark answers that for this Mac, Pi configuration and Elixir workload.

This memo distinguishes documented interfaces, third-party measurements and design judgments. It contains no installation sequence. No software was installed, no repository was submitted to a provider, and no tests were run on the target Mac. Links point to the documentation or evidence behind each finding. Live documentation can change.

## What matters most

| Question | Evidence and consequence |
|---|---|
| What should decide the model? | A Claude plan can describe task scope and dependencies. A local classifier is most useful for unplanned requests. Pi can keep tool follow-ups on the same model. |
| What can run together? | Published M5 runs put each implementation model around 19–20 GB at 64K. Treat them as taking turns. A small classifier alongside one worker is plausible, though still unmeasured. |
| What preserves progress? | Git identifies code state. Markdown records intent, decisions and verification. Pi sessions preserve conversation. The oMLX cache saves computation. Each solves a different problem. |
| What threatens reliability? | Conflicting historical code, lost requirements during compaction, output limits, malformed tool calls and cache defects can look similar. Changing models alone cannot distinguish them. |
| What costs money? | Local inference requires no hosted router. Claude Code and Codex have separate authentication, usage limits and data policies. A local controller does not make their work local. |
| What can be reused? | Pi covers routing primitives. Existing packages cover isolated workers, CLI delegation or entire workflow graphs. No reviewed source establishes that this exact combination works unchanged. |

## Pi already has two relevant interfaces

### Model selection

[Pi’s model guide](https://docs.earendil.com/pi/latest/models) and [configuration reference](https://docs.earendil.com/pi/latest/models-configuration) distinguish chat models from classifiers. In `~/.pi/agent/models.json`, a local provider can expose chat through `openai-completions` and declare a separate model with `type: "classifier"` and `api: "typesafe-system-one"`. The classifier needs its own API field. Older Pi versions can interpret such entries as chat models. The installed version matters.

An extension can call `ctx.modelRegistry.classify()` without enabling code mode. Classifiers do not appear in `/model`. A [virtual model](https://docs.earendil.com/pi/latest/virtual-models) registered with `pi.registerVirtualModel()` does appear there. Pi includes a `jev-router.ts` example. The callback selects a physical model and thinking level. It cannot return another virtual model or a shell command.

| Pi request reason | Why the distinction matters |
|---|---|
| `user` | A new message can merit classification. “Continue” rarely contains enough information on its own. |
| `continuation` | A tool result belongs to an existing task. Pi exposes `previous` so the router can preserve the active model and its cache. |
| `retry` | `failed` identifies the failing model. A malformed tool response, context overflow and transient transport failure call for different handling. |
| `direct` | Compaction and other out-of-loop calls also reach the router. Treating a summarization request as new work could trigger an expensive model swap. |

Pi checks the physical destination’s context limit and can compact before sending. Changing models during the same conversation carries forward its history. It does not create a fresh worker. This distinction directly affects the original stale-context problem.

### External programs and isolated workers

[Pi extensions](https://docs.earendil.com/pi/latest/extensions) expose commands, tools, subprocess execution and session hooks. These are the relevant interfaces for Claude and Codex CLIs. An explicit command gives the user control over when a remote service sees a task. A tool exposed to the model permits autonomous dispatch within whatever rules the extension enforces.

[Pi’s CLI](https://docs.earendil.com/pi/latest/cli) supports a separate print-mode process with its own model. `--no-session` disables session persistence, so that process cannot later resume its transcript. It can still discover workspace instructions, tools and extensions. `--no-context-files` is a separate switch. [Pi sessions](https://docs.earendil.com/pi/latest/sessions) retain a working directory and branch history. A fresh thread, a separate working tree and restricted tool access are three independent properties.

## Reuse options and limitations

These are alternatives with overlapping responsibilities. Package descriptions are author claims. None received a security audit or a live compatibility test here.

| Candidate | What it contributes | Limit or tradeoff |
|---|---|---|
| [@pi-vault/pi-subagents](https://pi.dev/packages/%40pi-vault/pi-subagents) | Agent definitions, fixed `provider/id`, `inherit_context: false`, per-agent tools, turn limits, extension filtering, worktrees and saved chains. Named step outputs can feed later tasks. | A worker can still inherit project instructions. Passing entire previous outputs defeats isolation. Worktrees require explicit reconciliation and may omit untracked handoff files. |
| [pi-cli-subagent](https://pi.dev/packages/pi-cli-subagent) | Blocking read-only dispatch to Claude Code or Codex. Documents safeguards for hooks, configuration and MCP, and refusal when protection is unavailable. | Returns text inline. Its scope is a prompt hint. No background jobs, resumption or automatic Markdown persistence. Its restricted Claude tool set may conflict with web research. |
| [pi-taskflow](https://pi.dev/packages/pi-taskflow) | Graphs, script and agent nodes, approvals, budgets, retries, trace, resume and replay. Strongest candidate if durable workflow execution is central. | Larger runtime and configuration surface. Its compatibility matrix and real CLI behavior matter more than feature count. |
| [@alexlikevibe/pi-jev](https://github.com/iefnaf/pi-jev) | Cheap/strong routing on the user prompt, optional selective compaction. Ambiguous prompts keep the active model. | Documentation describes hosted transports. A configurable URL alone does not establish a working, fully local D3 integration. |
| [pi-jev](https://pi.dev/packages/pi-jev) | A different package. Supports a custom System One endpoint, tool discovery, typed judgments and optional compaction. | Its automatic routing primarily selects tools and skills. The two similarly named packages are not interchangeable. |
| [pi-cache-compact](https://pi.dev/packages/pi-cache-compact) | Attempts to reuse the live prefix when asking for a compaction summary. | A potential prefill optimization. It cannot guarantee that the summary retains the correct version of a file. Cache behavior depends on the serving stack. |

**Implication.** A small Pi extension is plausible when the missing behavior is just controlled CLI calls and saving outputs. A workflow engine earns its complexity if interrupted runs, branching, retries and audit history dominate the requirements. Multiple extensions independently changing models or overriding compaction complicate failure diagnosis.

### What other frameworks contribute

- [OpenSpec](https://github.com/Fission-AI/OpenSpec) separates change proposals, behavior, design and tasks. Its useful distinction here is between lasting requirements and a temporary change record.
- [GitHub Spec Kit](https://github.com/github/spec-kit/blob/main/docs/integrations/pi.md) has an explicit Pi integration with Markdown prompts. It supplies conventions for specifications and tasks. It does not by itself establish local model scheduling.
- [Superpowers’ Pi mapping](https://github.com/obra/superpowers/blob/main/skills/using-superpowers/references/pi-tools.md) shows how procedural skills can use an installed subagent tool. Its task and independent review conventions can be evaluated separately from the runtime.
- [GSD for Pi](https://github.com/open-gsd/gsd-pi) covers a much broader development lifecycle with project state and verification. It overlaps most with a custom orchestrator.
- [Ralph](https://github.com/snarktank/ralph) illustrates fresh processes with Git, a task record and progress notes carrying memory. An autonomous loop requires objective completion criteria, bounded retries and a way to stop repeated failures.

## Local decision models

[oMLX documents](https://github.com/jundot/omlx) the D3 family and `POST /v1/systemone`. Its default local API root is `http://127.0.0.1:8000/v1`. Pi’s System One classifier matches that interface on paper. Confirmed support at each end is different from a tested Pi → oMLX → D3 request. The real model identifier, authentication, API path, label mapping and returned probabilities remain installation-specific.

| Model | Nominal parameters | Rough BF16 weights only | Jev text index 0.3.2 |
|---|---:|---:|---:|
| [D3-lite](https://huggingface.co/vllm-sr/d3-lite) | 0.8B | 1.6 GB | 32.3 |
| [D3-nano](https://huggingface.co/vllm-sr/d3-nano) | 2B | 4 GB | 38.9 |

These are model-card index scores, not percentages of coding tasks routed correctly. Weight estimates use two bytes per nominal parameter and exclude runtime allocations. D3 answers constrained questions with probabilities and no free-form response. Lite has the lowest opportunity cost of the two. Nano’s general advantage does not establish a useful gain on this workload.

**Routing alternatives.** Explicit research, plan and review requests already convey intent. A planner can annotate each implementation item with affected modules, uncertainty, dependencies and acceptance tests. That context may be more informative than a short prompt sent to D3. D3’s clearest use is choosing between local workers for spontaneous tasks. A stable fallback is to retain the current local worker when the classifier is unavailable or uncertain. Remote access should depend on explicit workflow authorization, never solely on a predicted label.

A useful distinction for routing is **scope and uncertainty**, not prompt length. “Add a migration” could mean adding a nullable column or redesigning a backfill on a live table. “Continue” depends on the active task. An 80% threshold was floated earlier without calibration. Relevant evidence would be agreement on hand-labeled tasks, the cost of each kind of mistake, and how often the choice forces a model reload. No threshold has been validated.

## Local model quality and speed

[Meta’s comparison](https://dev.meta.ai/models/muse-glimmer) at xhigh reasoning reports DeepSWE 74.1 vs 63.0, FrontierCode 26.2 vs 16.1 and Terminal-Bench 4.1-AA 34.9 vs 21.2 for Muse Glimmer 1.5 and Qwen4-35B-A3B respectively. That supports trying Muse for hard changes. It does not measure local quantized Elixir agents. [Meta’s model card](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4) also reports **worse** AA-Omniscience for Muse (−5.9 vs 2.0). Its MLCR advantage (23.3 vs 5.6) concerns [medical records](https://artificialanalysis.ai/evaluations/mlcr-aa). Neither measure establishes fewer stale-code mistakes.

[Qwen4](https://huggingface.co/Qwen/Qwen4-35B-A3B) and Muse advertise about one million tokens. That is an architectural ceiling. The useful working limit also depends on the served build, Pi metadata, output allowance, memory, and the difficulty of tracking evolving state. Qwen4’s sparse attention budget is not a 2,048-token conversation limit. Its default thinking preservation can increase history if the client actually returns reasoning. The actual serialized request is decisive.

**Published M5 measurements.** Both community runs used 32 GB, a 10-core GPU, oMLX 0.8.9, Python code and DFlash. They used different weight and cache precisions. Throughput is tokens per second, memory is the benchmark’s reported peak.

| Run | Context | Prompt processing | Generation | Peak GB |
|---|---:|---:|---:|---:|
| [Qwen4 oQ3h, Affine4](https://omlx.ai/benchmarks/performance/hfdoreje) | 64K | 1,018 | 53.4 | 18.8 |
| Same Qwen run | 128K | 885.7 | 41.8 | 19.6 |
| [Muse INT4 gs64, Affine8](https://omlx.ai/benchmarks/performance/97f9c8tq) | 64K | 237.9 | 13.1 | 19.7 |
| Same Muse run | 128K | 186.5 | 16.1 | 20.2 |

At the 64K rates, 5,000 uncached input tokens and 2,000 generated tokens imply roughly **42 seconds for Qwen and 174 seconds for Muse**. The arithmetic is uncached input divided by prompt speed plus output divided by generation speed. It excludes model loading, tests, tool waits and retries. A completely cold 65,536-token Muse prompt alone takes about 275 seconds at that rate. The nonmonotonic Muse results caution against extrapolation. Output lengths differ across tasks. Whole-task time and correctness matter more than these projections.

[One community MLX repack](https://huggingface.co/seudonym/Muse-Glimmer-1.5-30B-QAD-INT4-MLX-4bit) pairs Meta’s INT4 model with a specific DFlash-2 drafter. The author reports about 19.28 GB of combined weights. This is a candidate, not a verified match for the benchmark build. The [oMLX release history](https://github.com/jundot/omlx/releases) documents model-specific fixes and long-prompt memory changes. Exact builds, drafting, KV precision, template and reasoning settings belong in any meaningful comparison.

**Residency.** Adding the separate 64K peaks gives 38.5 GB. Separate peaks are an approximation, but simultaneous comfortable residency is implausible on 32 GB with macOS, an editor, browser and BEAM processes. oMLX [documents LRU eviction, manual load/unload and a two-tier prefix cache](https://github.com/jundot/omlx). Its [server implementation](https://github.com/jundot/omlx/blob/main/omlx/server.py) also supports preloading pinned models. Pinning a router consumes part of the available budget. Batching compatible work avoids alternating large models, provided task dependencies allow it. Concurrent workers still compete for shared memory and bandwidth.

**Cache survival.** The SSD tier can restore saved blocks after restarts for matching prefixes. That does not guarantee a hit after a particular eviction. Model identity, template, tools, first differing token, cache capacity and implementation all matter. Qwen cannot reuse Muse’s computed attention state. A new task with a stable instruction prefix may reuse part of a same-model cache. A warm model can still have a cold prompt.

The earlier DeepSeek suggestion is outside the practical local envelope. Even the [V4.1 Flash 1214 Q2_K_S build](https://huggingface.co/ggml-org/DeepSeek-V4.1-Flash-1214-GGUF) lists 298 GB. It offers little value as another local candidate here.

## Diagnosing the apparent context corruption

A [Qwen4 community experiment](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/179) flagged repetitive or suspect reasoning in 15/20 runs with historical tool results and 7/20 without. The prompts also shrank from roughly 166K to 77K. Strict repetitions alone were inconclusive. [Another engine report](https://github.com/Niko1221/Strata/issues/10219) describes repeated calls at 49K–240K. These reports justify testing history quality. They do not prove a cache defect or identify a universal failure threshold.

| Symptom | Plausible explanation | Discriminating evidence |
|---|---|---|
| Model cites an old function signature | Old and current versions coexist | Compare the latest file with the actual prompt. A fresh task with the current file and the same goal is the useful control. |
| Requirements vanish abruptly | Compaction, dropped messages or client budget | Match the first bad turn with Pi’s compaction record, summary and actual prompt token count. |
| Tool arguments end mid-object | Output cap, reasoning budget or parser/template mismatch | Inspect the raw finish reason, output length, original tool arguments and parsed event. |
| Same action repeats after an error | Unhelpful tool feedback or model loop | Compare normalized tool name, arguments, exit status and whether the working tree changed. |
| Warm runs fail where cold replays succeed | Possible prefix reuse problem | Repeat the identical serialized request with and without a verified cache hit. Hold build, generation options and seed where supported constant. A single stochastic difference proves little. |
| Replies slow sharply after delegation | Eviction, cold prefill, swapping or thermal pressure | Correlate model load events, cache reads, time to first token, macOS memory pressure and sustained throughput. |

[Pi’s compaction reference](https://docs.earendil.com/pi/latest/compaction) documents a default 16,384-token reserve and 20,000 recent tokens retained. The automatic trigger is context usage above the configured window minus the reserve. For a 65,536-token window that means above 49,152 tokens. At 131,072 it means above 114,688. **Raising the window can postpone compaction well beyond the point where work becomes unreliable.** The reserve is a trigger, not the summary length. These are defaults, not confirmed settings on this Mac.

### What belongs in context

| Information | Strongest source | Failure avoided |
|---|---|---|
| Requested behavior and constraints | User request and approved decisions | A summary invents or drops a requirement |
| Current implementation | Live files, Git status and diff | Old snippets override newer edits |
| Remaining work | Bounded task description, dependencies, acceptance checks | A worker needs the whole conversation |
| Verification | Exact command, outcome, relevant failure excerpt and code revision | “Tests pass” refers to an earlier tree |
| Prior attempts | Short records of rejected approaches and why | Repeated exploration and long log replay |

Selective pruning preserves exact text but can keep the wrong version. Summaries save tokens but can drop exceptions. A fresh worker removes history conflicts but must receive dependencies and constraints. A repository map helps locate code, and semantic search can help with conceptual queries. Neither substitutes for opening a current definition. [Aider’s repository map](https://github.com/Aider-AI/aider/blob/main/aider/website/docs/repomap.md) is a useful example of ranking connected definitions under a token budget. Persistent vector storage adds index freshness, privacy and maintenance questions without evidence yet that symbol search is insufficient.

### Elixir and Phoenix

[Expert](https://github.com/expert-lsp/expert) is the official Elixir language server. [ElixirLS](https://elixir-lsp.github.io/elixir-ls/features/) documents references, workspace symbols and hover documentation. These can narrow a query to the relevant module and callers. Text or syntax searches remain useful for Phoenix routes, HEEx, macros, dynamic dispatch and generated functions. [@lustepe/elixir-pi](https://pi.dev/packages/%40lustepe/elixir-pi?page=46) advertises an Expert bridge and automatic format, compile and Credo hooks. Per-edit hooks can introduce latency and repeated logs, especially on an umbrella project.

[Tidewave MCP](https://tidewave.hexdocs.pm/mcp.html) exposes the running app, including database queries and code execution. It can answer questions that static navigation cannot, such as runtime configuration. Its permissions exceed passive source inspection. Any decision to expose it to remote research or review must consider database contents, secrets and side effects. Separate worktrees can still share a database, build cache, ports or background job queues.

## Claude and Codex as independent readers

| Property | Claude Code | Codex CLI |
|---|---|---|
| Noninteractive interface | [`claude -p`](https://code.claude.com/docs/en/cli-reference) returns a result in text or structured formats. `--tools` restricts available tools. `--allowedTools` preapproves matching actions. | [`codex exec`](https://learn.chatgpt.com/docs/non-interactive-mode) supports `--sandbox read-only` and `-o` for the final message. Structured events and the final report serve different purposes. |
| Subscription access | [Anthropic’s October 2026 guidance](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan) says plan sign-in draws from subscription limits for print mode. API keys use a different billing route. | [OpenAI authentication](https://learn.chatgpt.com/docs/auth) distinguishes ChatGPT sign-in from API-key billing. Workspace permissions and quotas apply. |
| Boundary | Repository reading and external web research are distinct capabilities. Web search can expose query text. | A read-only review can inspect changes. Compilation and tests often require writes. Project MCP servers may execute outside the sandbox. |

A local parent can save the final response to Markdown while the reviewer has no workspace write tools. A successful process exit alone does not establish a useful artifact. Empty replies, quota messages, truncated text and partial files need to remain distinguishable from a valid research report or a clean review. Direct shell redirection can truncate an existing report before a failing invocation. Temporary output, validation and atomic replacement address that failure mode. Passing task text as data avoids interpreting it as a shell command.

**Confidentiality.** Both cloud CLIs can transmit prompts, file excerpts and tool results. Read-only settings limit mutations, not disclosure. A suggested path in a prompt is not access control. A restricted export of approved context offers a narrower boundary than running against the full checkout. Work code depends on the organization’s approved accounts, repositories and data handling rules. Local Pi extensions also execute code with host privileges. Third-party packages, project hooks, configured MCP servers, logs, cached prompts and transcripts all belong in the trust assessment. Local-only work needs a way to stay local if a model or classifier fails.

## Markdown as a handoff between independent sessions

The following describes what the artifacts must communicate for the next reader to reason correctly. Filenames are illustrative within a task directory, not an imposed project layout.

| Record | Information worth preserving |
|---|---|
| `request.md` | Original goal, non-goals, privacy boundary and acceptance criteria |
| `research.md` | Evidence, references, uncertainty, relevant symbols and observed repository revision |
| `plan.md` | Task identities, scope, dependencies, expected behavior and checks. A model suggestion is advisory. |
| `progress.md` | Completed, blocked or remaining items, touched files, latest verification and outstanding assumptions |
| `review.md` | Exact base and reviewed state, prioritized findings with file locations, evidence, impact and checks that were not run |
| Decision record | Only durable choices and their reasons. A separate file is optional. |

A commit hash alone does not identify uncommitted work. A review scope can include committed changes since a base, staged and unstaged edits, and relevant untracked files. Plain `git diff` misses several of these. A base revision plus a snapshot or diff fingerprint and untracked-file inventory makes stale reviews detectable. A report generated before subsequent edits is historical evidence. Keeping generated notes outside the reviewed change avoids accidental commits and self-referential diffs. Separate worktrees may need explicit access to the handoff.

A review can remain independent by giving Codex the user’s requirements, agreed constraints, actual change and test evidence, without the implementation model’s reasoning transcript. A reported issue needs a concrete failure case. Disagreement or a recurring finding with no code change is a useful stopping signal. An empty review is not evidence of approval.

## Evidence still missing for this Mac

These questions determine the value of the setup. Public docs cannot answer them. No benchmark or credential check below has been represented as completed.

| Unknown | Evidence that would resolve it |
|---|---|
| Actual compatibility | Installed Pi, oMLX, Claude and Codex versions, local model IDs, enabled extensions, model metadata, actual CLI authentication mode and a synthetic classifier response with known labels |
| Cause of degraded coding sessions | Redacted failing transcript around the first incorrect turn, active model template, token counts, tool events, finish reason, compaction record and cache-hit status |
| Cost of choosing Muse | Cold and warm load time, Qwen → Muse → Qwen latency, time to first token, peak memory pressure and swap with the editor and Elixir apps open |
| Benefit of D3 | Routing decisions compared with explicit commands, task annotations and a keep-current-model baseline. Measure avoidable swaps and errors, especially underestimated high-risk changes. |
| Best implementation model | Equivalent tasks from the same starting tree with the same tests, tool access and wall-clock budget. Compare Qwen alone, Muse alone and mixed assignments. |
| Value of framework complexity | Frequency of interrupted tasks, lost work, duplicated fixes, large handoffs and cases requiring concurrent edits |
| Acceptable boundaries | Which repos permit cloud access, whether web research may include project identifiers, where artifacts persist and whether a review may trigger automatic changes |

**Useful evaluation cases.** A small pure-function change with tests, a cross-module Ecto query regression, a Phoenix LiveView state bug, and a long task where an earlier API signature becomes obsolete exercise different failure modes. For the last case, a discriminating check is whether the worker uses the newest signature and preserves a requirement from the original request. A controlled case in which a tool returns an error also reveals loops and recovery quality.

**Primary outcome.** Wall-clock time to a patch that passes agreed checks and independent review, including all reloads, retries and human interventions. Secondary measures include first-pass success, verified defects, stale references, repeated calls, tokens read from cache, output tokens and cloud quota use. Small repeated comparisons with median and range are more informative than a single impressive throughput figure. Record build, task and configuration metadata separately from raw code. A compact local log is enough for early comparisons. SQLite becomes useful if querying many runs matters.

**Bottom line.** The integration risk is concentrated in real tool-call behavior, memory pressure and trustworthy handoffs. Pi already supplies enough routing primitives to evaluate the idea without paying for Jev. The largest remaining uncertainty is how often a stronger local model saves more time in avoided rework than it spends loading and generating text.


## Local installation audit · 28 December 2026

Read ~/.omlx/settings.json and model_settings.json without copying credentials. Port 8000, global context 32768, both output defaults 16384, temperature 1, top-p 0.95, force_sampling false. Qwen4 top-k 20 and Muse 64. Both saved template efforts are high. Muse explicitly disables thinking. Low effort is unconfirmed. Muse has A8 prefill from 128 tokens and adaptive DFlash with the seudonym 4-bit DFlash2 drafter. Historical server.log.2026-12-27 records drafter loading and A8 kernels. Qwen MTP enabled. Despite saved PLE offload false, server.log at 11:45:40 records forced SSD placement for memory fit and Lightning MTP activation. Recheck new load logs before claiming current runtime behavior.

Installed /Applications/oMLX.app/Contents/Resources/omlx/server.py lines 4245, 5399 and 9002 define authenticated discovery, chat and template-aware tokenization. Tokenization reports count and max_model_len without enforcing it. Static compatibility verified only. See [benchmark record](benchmarks.md).

### Runtime verification · 28 December

Discovery returned qwen4, muse and a separate DFlash2 drafter. Server logs at 15:47–15:49 confirm forced PLE SSD placement, Lightning MTP, Qwen unload before Muse, A8 kernels and drafter attachment. Installed omlx/model_settings.py merge_chat_template_request_kwargs gives unforced request keys precedence. Qwen encoding_qwen4.py maps false plus high to a conflict. Muse chat_template.jinja maps effort to strength and does not reference enable_thinking. Flag alone yielded reasoning on both. Explicit chat_template_kwargs.reasoning_effort off yielded zero reasoning tokens on Qwen. Muse low still used 130–263 reasoning tokens. Earlier export thinking_used metadata alone cannot verify actual generation mode.

### Explicit effort controls verified locally

The current Qwen4 model entry includes a dedicated enable_thinking false alongside high template effort. In matched.py the template kwargs explicitly set enable_thinking true plus reasoning_effort high or low. Both produced reasoning tokens. Off with false produced zero. For Muse, set reasoning_effort low in chat_template_kwargs. This still generates reasoning. The benchmark sets temperature zero and max_tokens 2048 for small JSON answers. Neither value has been optimized for production code generation. The Pi models.json loopback provider observed here lists basecompute models, so verify the actual outbound Pi request before assuming any of these oMLX overrides reach the engine. No existing Pi configuration changed.

## Architecture decision evidence · 28 December 2026

The longer Pi test preserved all required fields across full history, forced compaction and a supplied handoff. Qwen4 completed the read-heavy sequences faster overall. Muse answered the final full-history questions faster. Both are useful observations for manual model selection. Neither supports adding an automatic router. See [measurements and limits](benchmarks.md). Claude CLI and Codex CLI writing one-shot reports is the chosen operating convention. No automated exchange or cloud evaluation is required for this decision.

## Retention experiment outcome · 29 December 2026
Measured results are in [benchmarks.md](benchmarks.md). The article's cross-file advantage for Muse was neither confirmed nor ruled out here: runtime, hardware and quantization differ, and our result is confounded by the output cap. Local finding worth carrying: at high effort Qwen4 often spent a whole 8,192-token response without writing a file. Pi 1.12.0 clamps max_tokens to the remaining context, so the installed profile no longer sets that cap.

## Head to head outcome · 29 December 2026

Later evidence supersedes the retention outcome above: see [report](results/head2head-v1/report.md). Equal pass counts, Muse 5.8x faster on the complex set; Muse is the default.
