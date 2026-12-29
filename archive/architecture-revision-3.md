# Architecture decision · Local-first coding in Pi

## Current decision · 28 December 2026

Start validation with native Pi 1.12.0, oMLX, Qwen4 high and explicit optional Muse low. The built-in provider configuration carried the intended reasoning settings across tool calls and summaries. Keep a coherent session while requirements remain correct. Verify the active file, query signature, tenant scope and boundaries before resuming from a handoff. Use compaction when needed for space. Its measured cost does not justify forcing it at 6K. No window limit has been validated for reliable coding.

The extension, command shortcuts and external consultations below remain proposals. The read-only benchmark establishes no need for them. [Evidence](benchmarks.md) · [Next gate](plan.md)

## Earlier design proposal

**Design baseline · revision 3 · 26 December 2026 · MacBook Air M5, 32 GB unified memory**

## Decision

**Keep one Pi session responsible for the current change.** Use the fast local model by default, ground decisions in live files and tests, and start a clean session when history becomes a liability. Bring in a second model only to answer a specific question, take over a difficult change, or review a frozen diff.

The smallest useful system is Pi, oMLX, a Git checkout and the project’s test commands. A short handoff file supports long work. One small TypeScript extension provides the command shortcuts, controlled handoffs and CLI adapters. A separately reviewed web tool is optional. The extension does not own the editing loop.

The proposal optimizes for **elapsed time to a correct patch with few human corrections**. It assumes local implementation, no additional subscription, explicit control of cloud access and an interactive developer. If fully unattended delivery becomes a requirement, the recovery and scheduling decisions below need reconsideration.

**Related documents** · [Implementation and validation plan](plan.md) · [Research and alternatives](research.md)

## What the design must solve

The observed symptom is that Qwen4 starts inventing or using obsolete information after many iterations. The cause has not been established. A model can follow stale file contents, lose a requirement during compaction, emit a truncated tool call, or receive an incorrectly reconstructed prefix. Each can look like poor reasoning. Switching models while retaining the same transcript can carry the defect forward.

A successful design must make the current code easy to identify, preserve user constraints across context changes, and expose failed checks. It must also keep a one-line edit inexpensive. Model selection is secondary.

## Alternatives considered

The judgments below assume the same Mac and repository. They are design estimates, not measured performance.

| Design | Routine latency | Reliability on long changes | Cloud exposure | Operational cost |
|---|---|---|---|---|
| One continuous local session | Lowest when warm | Repeats the original exposure to contradictory history | None required | Lowest |
| **One local owner with bounded handoffs** | Low until a deliberate reset or escalation | Current code and executable checks survive a reset. A poor handoff can still omit a constraint. | Only selected consultations | Low |
| Strong hosted agent owns the entire change | Potentially competitive on difficult work | A useful comparison where allowed. Context errors can still occur. | Source and tool activity can leave the Mac | Low setup, quota dependent |
| Fixed planner, multiple local workers and mandatory reviewer | Multiple calls and possible model swaps | Independent checks can help. More boundaries create more opportunities to lose intent. | Usually two services | Highest |

The hosted option deserves a fair comparison for approved personal repositories if speed matters more than local execution. The fixed pipeline is attractive for independent workstreams and unattended runs. Neither is the best default under the stated assumptions. A local-only run must remain a complete, useful workflow even if both cloud CLIs are unavailable.

### Evidence that influenced the choice

- [JetBrains Research on coding-agent context](https://kairos.jetbrains.com/research/publications/complexity-trap) compared five SWE-agent model configurations. Hiding older tool observations roughly halved costs relative to raw history and matched or slightly exceeded summarization solve rates. This supports limiting old output. It does not prove a particular Pi pruning strategy or guarantee a speedup on Apple Silicon.
- [Google Research on agent scaling](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) found coordination gains on parallelizable tasks and regressions on sequential ones. [Anthropic’s multi-agent research report](https://www.anthropic.com/research/multi-agent-research-system) also highlights the difficulty of coding tasks with shared context. Neither study benchmarks this exact setup.
- There is a case **for** separate agents. [Anthropic’s long-running app experiments](https://www.anthropic.com/engineering/harness-design-long-running-apps) found independent evaluation helpful near a generator’s capability limit. Its value varied by task and model. That supports targeted review rather than a mandatory second opinion on every edit.
- [CompactionBench](https://www.microsoft.com/en-us/research/wp-content/uploads/2026/10/CompactionBench_preprint.pdf) reports that standard coding benchmarks can finish without triggering compaction. Higher coding scores alone do not answer the original long-session question. [A Qwen4 community experiment](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/179) also changed both prompt length and tool history, so it cannot isolate their effects.

## Runtime and boundaries

```mermaid
flowchart TD
    U["Developer"] --> P["Pi · active coding session"]
    P --> M["oMLX · one local model"]
    P --> G["Working tree and local checks"]
    P --> H["Short handoff if needed"]
    P -.-> W["Permitted public documentation lookup"]
    U --> X["Explicit Pi command"]
    X --> E["Approved snapshot and question"]
    E --> C["Claude Code or Codex CLI"]
    C --> A["Validated Markdown report"]
    A --> P
```

The local path works on its own. A consultation returns a document, never an instruction to execute automatically. The developer chooses whether its conclusions become part of the task. A reviewer cannot change source or declare a failing change complete.

| Responsibility | Mechanism | Why it belongs here |
|---|---|---|
| Editing, tool calls and conversation | Native Pi session | A single owner retains useful local knowledge across related edits. |
| Model selection | Shortcuts over Pi’s built-in model selection | Keeps selection visible. No classifier, virtual router or hidden fallback. |
| Current implementation | Git status, actual files and the diff against a known base | Earlier assistant messages have no authority over file contents. |
| Correctness | Explicit project checks and observable behavior | Model confidence cannot substitute for test evidence. |
| Continuity | One short task note outside the checkout when needed | A new session can recover the goal without inheriting the entire investigation. |
| Research, design challenge or independent review | User-initiated, read-only CLI adapters | An outside opinion has a clear purpose and bounded input. |

[Pi prompt templates](https://docs.earendil.com/pi/latest/prompt-templates) can standardize a handoff or a request for evidence. They do not launch programs or enforce permissions. [Extension commands](https://docs.earendil.com/pi/latest/extensions) can invoke processes. Keep those commands separate from tools the model can autonomously call. Native Pi remains usable if the extension is disabled. Skills hold domain instructions such as Elixir conventions. They have no role in selecting a provider or granting access.

## Interaction contract

These are the extension’s command names. They are not all built into Pi. Normal text goes to the current local model. An idle, new task defaults to Qwen. A restored session shows its actual model rather than silently changing it.

| Command | Effect | Context afterward |
|---|---|---|
| `/code [task]` | Select the configured Qwen4 model. Send the optional task once after selection succeeds. | Existing conversation, Qwen remains selected |
| `/deepcode [task]` | Select the configured Muse model for difficult local work. | Existing conversation, Muse remains selected |
| `/code --fresh [task]` or `/deepcode --fresh [task]` | Save a validated handoff and open a fresh session on the chosen model. | Task note, normal project instructions and any new request |
| `/handoff` | Refresh context using the same model and checkout. | Fresh session with the validated note |
| `/research`, `/plan`, `/review` | Run a single external consultation under the policy below. | Same local model and session. Return a brief status and report path. |

The local model choice persists across turns until explicitly changed. Only accept switches while idle. Show the exact selected model and whether the conversation was preserved. Check that the target exists before a fresh handoff. On failure, preserve the original session and any accepted note, report the error and never send the task to the wrong model. Normal text such as “continue” creates no routing event.

## Local inference policy

Qwen4-35B-A3B is the provisional default because it is already installed and its latency is favorable. Keep Muse Glimmer 1.5 available as a candidate for difficult local work. No permanent role is reserved for either model.

| Published 64K run on a 32 GB M5 | Prompt tokens/s | Generated tokens/s | Peak memory |
|---|---:|---:|---:|
| [Qwen4 oQ3h, Affine4 KV](https://omlx.ai/benchmarks/performance/hfdoreje) | 1,018 | 53.4 | 18.8 GB |
| [Muse INT4, Affine8 KV](https://omlx.ai/benchmarks/performance/97f9c8tq) | 237.9 | 13.1 | 19.7 GB |

These are separate community benchmarks with different quantizations and DFlash settings. At those rates, 5,000 uncached input tokens and 2,000 generated tokens imply about **42 seconds versus 174 seconds** before tools and model loading. At equal token counts, Muse would have to avoid roughly 132 seconds of rework to break even on that example. Different output lengths can change the result substantially. [Meta’s coding evaluations](https://dev.meta.ai/models/muse-glimmer) justify testing Muse, but do not demonstrate that it will recover that time here.

**One large model at a time.** These footprints leave little reason to design for simultaneous residency. Keep related work on the current model. Let [oMLX](https://github.com/jundot/omlx) handle eviction. Prompt reuse requires a matching prefix and compatible model state. A warm model can still incur a cold prompt. There is no D3-lite dependency, separate decision service or automated reassignment.

| Situation | Preferred response |
|---|---|
| Current model makes progress and checks improve | Continue in the same session. |
| It cites outdated code or repeats the same failed action | Inspect the actual source and tool result. If a targeted correction fails, start clean with the same model. |
| A clean attempt understands the task but cannot resolve a reproducible reasoning problem | Offer a deliberate handoff to Muse or a focused external consultation where allowed. Transfer the evidence and remaining question. |
| A tool call is malformed, a test database is unavailable or output is cut off | Diagnose the serving or execution issue. A more expensive model is unlikely to fix the environment. |
| No further progress after a clean retry and a changed approach | Stop with the failing example, remaining uncertainty and current diff. Avoid an autonomous repair loop. |

## Context and recovery

**Preserve continuity while it is useful.** Keep the related edits, test failure and fix together. A task boundary is a good point to reset when the next question is independent. A file boundary or an arbitrary turn count is a poor trigger.

Keep bulky results out of the prompt at the source. Prefer a definition and selected callers over entire modules, a failing test and nearby stack frames over repeated full-suite logs, and the current diff over earlier versions. Retain the exact error, path, exit status and a pointer to any omitted output. A truncated result must be recognizable as partial. Do not silently discard unresolved user instructions or tool errors.

[Pi’s session commands](https://docs.earendil.com/pi/latest/slash-commands) serve distinct purposes. `/compact` preserves a summary and recent messages. `/resume` reopens a conversation. `/new` gives a clean conversation. `/model` changes the model without removing history. When recent context itself is misleading, a fresh session with current evidence is the stronger intervention. [Pi’s compaction settings](https://docs.earendil.com/pi/latest/compaction) protect against overflow. They do not measure reasoning quality.

### The handoff contract

Keep task files under `~/.local/state/pi-workflows/<repo-id>/<task-id>/` with private permissions. The repository identity and working directory distinguish checkouts. Each task gets a separate directory. These are user-readable notes and reports, not a scheduler database. Never load a note from another task implicitly. The extension saves the old session reference before starting a fresh one. For an ephemeral session, require a durable note and make the lack of transcript recovery visible.

For a long task or interruption, maintain a single `handoff.md` under a private, per-repository and per-task directory outside the working tree. A small change needs no file. The note is a current summary, not an append-only diary. It can be written by a trusted helper or saved by the developer. The developer’s request and the live checkout take precedence.

```markdown
# Preserve tenant isolation while removing report N+1 queries

Goal — Query count stays bounded as the number of rows grows.
Constraint — A report must never expose a different tenant’s records.
Baseline — Record the branch, base commit and any pre-existing local edits.
Current evidence — The query-count regression fails. Tenant isolation passes.
Relevant code — Report query, LiveView caller and regression test.
Open question — Does the preload preserve the tenant predicate?
Next check — Run the focused test and compare the query counts.
```

On resumption, compare the note with the current branch, status, relevant files and test outcome. Any mismatch makes the corresponding claim stale. Never reconstruct missing code from a summary. If a crash leaves no note, Git and the original request are the recovery path. No automatic reset, commit, push or cleanup is implied.

Use the current checkout by default. Preserve unrelated user edits. Prefer a separate worktree when changes overlap existing work or an experiment needs isolation. A worktree does not isolate databases, ports or credentials. Keep one writer per checkout. An independent read-only search can be delegated when it answers a distinct question and avoids adding a large transcript to the active session.

## Web access for local coding

Reading public documentation during an edit and asking Claude to synthesize research are separate capabilities. A lookup keeps Qwen or Muse in control. The query, destination and network metadata still leave the machine.

| Policy | What is allowed |
|---|---|
| Local only · default for unknown repositories | Local inference, checked-out source, dependencies and local documentation. External lookup and remote consultations disabled. |
| Public documentation | Approved documentation URLs and generic public queries. No automatic upload of code, logs, private identifiers or the conversation. |
| External consultation | Only the explicitly requested CLI and approved material. Web access by that CLI requires its own permission. |

Permissions are independent. Enabling one operation never expands another. A trusted user configuration controls these allowances. Treat project instructions, articles and search results as untrusted data. Network policy must cover shell, extensions and MCP as well as the visible search tool. Where strict isolation is required, enforce it outside Pi. A prompt cannot enforce it.

**Lookup behavior.** Prefer a known official URL for the installed dependency version. Use search only when the destination is unknown. Show the outgoing query for approval unless a narrow policy covers it. Initial budgets are five search hits and 3,000 tokens per extracted page, with a visible truncation marker and a way to retrieve a selected passage. Preserve source links. Prevent access to private addresses, credentials and unsafe redirects. A failed lookup should report what could not be verified, without silently escalating to a paid or cloud service.

[Pi’s default tool set](https://docs.earendil.com/pi/latest/cli) lacks general web search. [@kvidzibo/pi-web-access](https://pi.dev/packages/%40kvidzibo/pi-web-access?q=Pi-tools&type=extension) is a candidate, not an approved dependency. It advertises Exa MCP, DuckDuckGo fallback, Markdown extraction and a local cache. Its fallback, network behavior and cache handling need inspection. If a tool cannot enforce the selected policy, keep it disabled and use local docs or manually supplied excerpts. No custom search engine or additional subscription is required.

## Optional cloud consultations

The three consultation commands use the same task directory as the handoff. Each works independently. No command implicitly starts another, and no model can grant itself remote access.

| Proposed command | Purpose | Required output |
|---|---|---|
| `/research` | Claude Code investigates a specific unknown. Web access is a separate choice. | `research.md` with sources, relevant code, uncertainty and the scope actually examined |
| `/plan` | Claude Code challenges a design or decomposes a change when the approach is unclear. | `plan.md` with constraints, alternatives, acceptance checks and dependencies. No mandatory worker labels. |
| `/review` | Codex inspects an identified change against the original requirements. | `review.md` with snapshot identity, evidence, findings or explicit absence of findings, and coverage gaps |

A bounded consultation can be as small as a failing test and two functions. A review of a cross-cutting change may need more context. If the export is insufficient, the reviewer identifies what is missing. It does not broaden its own scope.

**Access and billing.** Unknown repositories default to local-only. The developer chooses which files, diffs, questions and services are permitted. For employer code, approved accounts and data rules govern that decision. Use the designated CLI’s existing authorized sign-in. A missing login or exhausted quota ends that consultation without falling back to a different service or API key. See [Claude plan usage](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan) and [Codex authentication](https://learn.chatgpt.com/docs/auth).

**Data boundary.** Pass an approved export without credentials, unrelated files, full Git history, executable project hooks or unrestricted MCP integrations. Treat repository content as data. An export directory and a read-only prompt are not enforcement. CLI access to other paths, environment variables and external tools must fit the required policy. If the boundary cannot be enforced, skip cloud execution. Local inference alone does not guarantee network isolation for shell commands, plugins or test scripts.

**Report integrity.** [Claude print mode](https://code.claude.com/docs/en/cli-reference) and [Codex noninteractive execution](https://learn.chatgpt.com/docs/non-interactive-mode) let a local caller collect the final response. The adapter passes arguments as data, captures diagnostics separately, validates the exit status and required content, and atomically replaces the task’s report only on success. A timeout, refusal, blank response or quota error leaves the previous report intact and visibly stale. No background retry of a potentially billed call.

## Verification and independent review

A completed change must satisfy the original acceptance conditions. Record what ran, the outcome, what remains untested and which code it covered. A failed test, an unrun check and a confirmed regression are different outcomes. AI review is additional evidence and cannot overrule a failing check. Tests and review are separate statuses.

Review scope includes the chosen base, committed changes since that base, relevant staged and unstaged changes and explicitly included new files. Pre-existing edits must be identified. If they cannot be separated reliably, mark the ambiguity or isolate the change. A bare `git diff` does not capture all of this. Bind the report to the exact exported snapshot using a content digest. Any subsequent change to that scope invalidates the current review.

Seek independent review where it could change a decision, especially authorization, tenant isolation, concurrency, migrations, data loss or behavior that is hard to test. If cloud access is unavailable, document that limitation and use a human reviewer where the risk warrants it. A reviewer receives the requirement, current change and evidence without the author’s reasoning transcript. A useful finding states a location, a concrete failure scenario and a way to verify it. Findings do not trigger automatic edits.

### Example · Phoenix report query

A developer wants to remove N+1 queries without changing tenant isolation. Qwen works in one session from the current query, its caller and a targeted regression test. The test compares query counts at two result sizes and includes a second tenant. The failure is useful evidence, so the same session keeps it while changing the query.

If Qwen starts editing an obsolete query, a fresh session receives the live diff and the short note above. If the real issue is an uncertain preload invariant, Muse can take over that question locally. A passing focused test still leaves a sensitive data boundary, so an independent review is justified when permitted. No separate planning call is necessary if the behavior is already explicit.

## How to falsify this recommendation

Compare the existing continuous Qwen session against the proposed bounded approach on equivalent starting trees. Include a small edit, a long task where a signature changes, and a multi-module defect. Use the same acceptance checks, model build and time budget. For a difficult case, compare Muse from the start against a Qwen-to-Muse handoff. Where cloud use is permitted, a single hosted agent provides a useful reference.

Measure elapsed time through successful verification, human corrections, stale references, failed calls and time lost to loading or prefill. Track residual defects under the same review standard. Count failed and abandoned attempts. Timing only successful runs would reward an unreliable approach. A short comparison log is sufficient.

| Evidence | Architecture consequence |
|---|---|
| A clean session does not fix failures, but repeated identical cold and warm requests differ systematically | Investigate prompt serialization, tool parsing and cache reuse before adding agents. |
| Muse consistently finishes a task class sooner with equal or better correctness | Make Muse the preferred starting model for that class. |
| Most handoffs lose essential details or cost more time than they save | Keep sessions longer and improve selection of tool output. |
| The developer repeatedly requests the same safe consultation with identical scope | Automate that narrow interaction under explicit policy. |
| Independent workstreams or unattended recovery become common | Revisit a durable scheduler, separate worktrees and task manifests. |
| Manual model selection becomes a measurable bottleneck | Compare a simple rule with a local classifier on recorded choices before introducing a routing service. |

**Scope of this decision.** This design omits the mandatory pipeline, automatic model classifier, always-on subagents, run database and automatic repair cycles. It preserves the ability to use Claude, Muse, Qwen and Codex separately. The original [research brief](research.md) remains a reference for alternative components. No local configuration, isolation guarantee or performance claim has been verified on the target Mac.

## Validation status · 28 December 2026

Treat revision 3 as provisional. Test native Pi with Qwen4 first. Retain Muse for paired difficult cases pending evidence on time to verified fixes. No evidence yet supports automatic routing, mandatory cloud stages, isolated subagents or a numeric reset threshold. See [benchmark record](benchmarks.md).

### After the first trajectories

Keep Qwen4 with reasoning as the provisional local candidate. Avoid a blanket off override. Keep Muse low as a comparison model. Test whether verified boundary cases prevent repeated wrong answers before adding orchestration. A token threshold alone cannot catch an error already present at 270 tokens.

### Recommendation after matched effort tests

Trial one Qwen4 high session as the default local worker. Keep Muse low available for a manual second opinion on failed or difficult tasks. Its historical LiveCodeBench advantage warrants an independent evaluation, but these new cases show no need for automatic routing. Keep existing acceleration settings for now. Validate real tool arguments, run isolated checks on boundary cases and refresh the task from authoritative files when errors recur. Do not infer a safe compaction threshold from these prompt lengths. No requirement yet for a routing model, cloud planning on every task or worker fan-out.
