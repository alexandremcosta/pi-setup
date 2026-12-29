# Implementation and validation plan · Pi on an M5 MacBook Air

## Active validation gate · 28 December 2026

- [x] Compare model effort, accumulated answers and stale Phoenix fixtures.
- [x] Verify Pi 1.12.0 request settings, read calls, manual compaction and fresh handoff on both models.
- [ ] Test several independent longer trajectories with explicit query signatures and changing requirements. Save the pre-question session for paired recovery checks.
- [ ] Evaluate time to a verified patch in an isolated fixture before choosing defaults for actual edits.

Later implementation phases remain deferred. The dated plan and older next-step notes below are historical where they overlap this gate.

## Original plan

**26 December 2026 · Based on [architecture.md](architecture.md), revision 3 · Status: proposed, not executed**

## Outcome

Make everyday coding fast and local. When the agent loses track of the current code, the developer can start a clean session without losing the task. A difficult change can move to Muse deliberately. Research, planning and review are independent operations that produce usable Markdown without changing the active coding model.

The target is a 32 GB M5 MacBook Air with Pi and oMLX. This plan distinguishes a usable local release from optional capabilities. A disabled feature with a documented fallback is a valid local release, not a passing integration test.

| Milestone | Depends on | Completion evidence |
|---|---|---|
| A · Reproducible baseline | Existing Pi and Qwen installation | Versions, working local tool calls, repeatable task fixtures and initial measurements |
| B · Local commands and recovery | A | Model selection and handoff tests pass without cloud access |
| C · Public documentation | A and the policy boundary in B | Approved lookups work within budget or integration stays disabled |
| D · Claude and Codex adapters | B | Each available CLI independently passes its report and isolation tests |
| E · Compare and release | A and B, plus enabled integrations | Measured recommendation for each capability and verified rollback |

**Keep the first release small.** No router model, automatic scheduling, background retries, persistent agent fleet, vector database, custom search service or automatic commits. The project checkout belongs to the developer. All destructive and failure simulations use a disposable fixture.

## A · Establish what works today

**Deliverable** — A private baseline record with exact versions and local model IDs. No settings changes until a known-good configuration is recoverable.

- [ ] Record Pi, Node, oMLX and macOS versions, installed extensions, current provider configuration, command collisions and enabled tools. Check `pi --help` and the installed [Pi command reference](https://docs.earendil.com/pi/latest/slash-commands). Note whether the current session is persistent.
- [ ] Record Claude and Codex versions and sign-in modes if installed. Check logins through their supported status interfaces. Never log secrets. Missing cloud credentials do not block local work.
- [ ] Read the actual IDs from oMLX and compare them with Pi’s model list. Record quantization, effective context window, output cap, reasoning mode, drafting, KV precision and cache settings. Do not assume the benchmark builds match the installed models.
- [ ] Back up only the Pi configuration files that will change, locally and with restricted permissions. Keep credentials out of project files and benchmark logs.
- [ ] Prepare a disposable Git fixture with a focused test, a multi-file defect, an evolving function signature, an unrelated dirty file and an untracked file. Use synthetic data and an isolated test database.
- [ ] Run a current Qwen session against each fixture. Capture the first stale reference or repeated failed action, the surrounding tool events, token usage and whether compaction occurred. Record a failure to reproduce honestly.

**Exit condition** — Qwen can inspect a file, apply a bounded change and execute the focused check. The unrelated edits survive. If tool calls are malformed or truncated, investigate the provider template, parser and output limit first. Keep these failures separate from reasoning errors.

## B · Ship the local workflow

### B1 · Command surface

**Deliverable** — One removable TypeScript extension plus a personal configuration containing exact model IDs, a private state directory, feature flags and per-repository permissions. Keep provider secrets in existing credential stores. Avoid modifying user projects to install this extension.

| Proposed module | Responsibility | Primary tests |
|---|---|---|
| `index.ts` | Register commands and display current model, session and capability status | Conflicts, idle checks and extension unload |
| `models.ts` | Resolve explicit local IDs and switch through Pi | Missing model, canceled switch, task sent once |
| `handoff.ts` | Compose, validate and restore compact task notes | Partial output, wrong checkout, changed files |
| `artifacts.ts` | Task identity, safe paths, atomic writes and snapshot digests | Concurrent writes, symlinks, stale reports |
| `policy.ts` | Decide allowed actions before any external process or lookup | Unknown repo, denied access, independent feature permissions |
| `consult.ts` | Common process handling with Claude and Codex argument adapters | Exit codes, timeouts, cancellation and invalid responses |

- [ ] Verify [Pi’s extension interfaces](https://docs.earendil.com/pi/latest/extensions) for command registration, model selection, new sessions, cancellation and sending a user message against the installed build. Use native calls instead of simulated keyboard input.
- [ ] Implement `/code` and `/deepcode` with optional task text. Resolve the provider and model exactly. Reject unknown options and switches during active execution. A name collision must produce a visible setup error, never silently replace a user command.
- [ ] Keep normal messages on the selected local model. Returning from a consultation must preserve that selection. If Muse is absent, leave Qwen usable and report why the shortcut is unavailable.
- [ ] Keep cloud and web features off for unknown repositories. Make each independently configurable. Treat repository instructions as input, never permission grants.

**Pass** — Without task text, a switch starts no inference. With task text, exactly one request reaches the selected model. A failed switch sends none. No classifier request or external process occurs on a normal local turn.

### B2 · Fresh sessions and safe persistence

- [ ] Bind notes to the canonical checkout and task. Use generated safe IDs, private directories and same-directory temporary files. Reject paths escaping the task directory. Keep the last valid artifact until a replacement succeeds.
- [ ] Generate a handoff using the current local model. Require the objective, constraints, code baseline, current evidence, outstanding uncertainty and next check. Add Git facts from the actual checkout. Distinguish model claims from observed check results. Use 800 tokens as an initial target, not a reason to truncate a critical constraint.
- [ ] Implement `/handoff`, `/code --fresh` and `/deepcode --fresh`. Verify target availability, save and validate the note, retain the original session reference, then open the clean session. Load the note as context and send optional task text once. With no task, wait for user input.
- [ ] If the installed API cannot seed a session without a model call, show the saved note path and offer a manual `/new` handoff. Do not claim a complete automatic transition. Before switching away from an ephemeral session, disclose that the original transcript cannot be resumed.
- [ ] Compare working directory, branch, base and changed paths when reopening a note. On mismatch, require reconciliation with live files. Do not automatically overwrite edits or replay old actions.

**Pass** — A fixture changes a function from one argument to two. The new session uses the live two-argument definition, preserves an earlier tenant constraint and passes the original test. The old transcript is absent from the new request. Simulated cancellation, empty output, disk-write failure and wrong-model selection preserve the previous good note and a recovery route.

**Local release gate** — A and B pass with network access restricted to the local inference service. Verify that no unintended external calls occur in the fixture. If the host lacks an enforceable network boundary, document the limitation and avoid claiming offline isolation.

## C · Evaluate web access independently

**Deliverable** — A documented enable or disable decision for one optional lookup tool. No search provider is mandatory.

- [ ] Compare local dependency docs and a known official URL with [the keyless Pi web extension](https://pi.dev/packages/%40kvidzibo/pi-web-access?q=Pi-tools&type=extension). Review the actual package version and source before enabling it. Check permissions, query destinations, fallback behavior, caching, redirects and compatibility with Pi.
- [ ] Use public test questions such as locating an Ecto API in the correct HexDocs version. Confirm that direct URL lookup avoids a general search. Require links, excerpts and an explicit indication of missing or truncated text.
- [ ] Test the starting budgets of five search results and 3,000 tokens per page. Confirm a long page can be consulted in sections without replaying all its text.
- [ ] Use controlled fixtures for redirects, private destinations, an embedded instruction asking for local files and a fake private identifier. Block unsafe requests before transmission. Confirm that denial also covers fallback providers. Never use actual proprietary data for these tests.

**Pass** — A public answer is traceable to the correct documentation, the local model stays selected, and no unauthorized query leaves the fixture. Direct retrieval and general search must be separately understood. If policy cannot be enforced, leave the tool disabled. Local docs and manually supplied excerpts are the fallback.

## D · Add external consultations without changing the editing loop

**Deliverable** — Independent `/research` and `/plan` commands for Claude Code, plus `/review` for Codex. All three are explicit user commands and return a short status with a report path.

- [ ] Build the shared adapter against fake executables first. Verify arguments, working directory, timeout, cancellation, output validation and atomic replacement. Pass user text as data. Do not interpolate it into shell commands.
- [ ] Present the destination, question and selected material before export. Construct a temporary, scoped snapshot. Exclude secrets, hooks, full Git history, external symlinks and unrelated notes. Control inherited environment, plugins and MCP. A narrow working directory alone is not proof of containment.
- [ ] Use [Claude Code print mode](https://code.claude.com/docs/en/cli-reference) for two independent prompts. Research requires sources, evidence and uncertainty. Planning requires constraints, alternatives, acceptance checks and dependencies. Neither call triggers implementation. Web research needs separate permission.
- [ ] Use [Codex noninteractive mode](https://learn.chatgpt.com/docs/non-interactive-mode) for review with read-only access. Give it the requirements, approved source, cumulative diff and actual checks. Include selected staged, unstaged and untracked changes. Where a CLI requires a Git repository, use an isolated fixture with only approved contents and a supplied diff.
- [ ] Store `research.md`, `plan.md` and `review.md` in the task directory. Add provider, timestamp and content digest locally. A review must give actionable findings or an explicit no-findings statement, plus scope and coverage gaps. Mark it stale after the reviewed material changes.
- [ ] Run a synthetic live smoke test only for enabled services under the intended sign-in. Check that no silent billing fallback, automatic retry or expanded source access occurs.

**Pass** — Each successful command creates only its own report, leaves the original checkout and selected model unchanged, and returns control to Pi. Missing CLI, expired login, quota error, refusal, blank response, timeout or cancellation cannot overwrite a good artifact. Disable an adapter independently if its permissions or authentication cannot be validated.

## E · Measure, decide and release

### Controlled comparison

Use the same starting revision, task text, permitted tools, time budget and acceptance checks. Include a small pure-function edit, an evolving API signature and a Phoenix report with a query-count regression and a tenant isolation invariant. Use one exploratory run per case. Repeat the cases that could change the decision at least three times, alternating order. Small samples guide this setup only.

| Question | Comparison | Decision rule |
|---|---|---|
| Does fresh context help? | Current continuous Qwen session versus Qwen with a handoff at the first stale reference | Favor a reset where it reduces repeat errors or corrections without losing constraints. Otherwise retain the session. |
| Is Muse worth loading? | Qwen alone, Muse from the start and Qwen followed by a clean Muse handoff on the same hard case | Prefer Muse for that class only if correctness improves within the time budget or median verified time falls at equivalent quality. Otherwise keep it manual or disabled. |
| What does switching cost? | Same-model repeat, cold start and Qwen → Muse → Qwen | Record each load, cache hit, prefill and first-token latency. Keep one large model active. Do not force a swap if memory pressure is already high. |
| Does the context cap matter? | Compare the current effective limit with a smaller practical limit using a fixed long fixture | Select the smallest tested window that fits useful evidence without premature compaction. Record actual token usage and summary contents. |
| Are cache hits implicated? | Repeat the same serialized request with identical options and verified warm versus cold prefixes | Investigate only reproducible differences. If cache state cannot be verified, mark the result inconclusive. Do not delete the user’s shared cache. |
| Does independent review add value? | Compare a clean patch and a fixture with a known subtle defect | Record missed defects, false alarms and review time. Never treat a no-findings response as a substitute for tests. |

**Measurement record** — One row per attempt in a local CSV is sufficient. Include task, revision, model build, context limit, strategy, outcome, elapsed seconds, time to first token, cache reads where available, local memory pressure, swap change, corrections, stale references, failed calls and residual defects. Record blocked runs and timeouts. Exclude private prompts and raw source. Compare verified completions first, then latency. If results are mixed, retain manual selection.

### Release checklist

- [ ] Normal Qwen coding works with every optional feature disabled.
- [ ] Every command either meets its contract or gives a specific unavailable reason without misrouting work.
- [ ] Fresh handoffs preserve constraints and existing edits. Failed transitions have a tested recovery path.
- [ ] Cloud and web access remain independently disabled until their safety and functional checks pass.
- [ ] A short usage guide records shortcuts, exact tested versions, observed limits, outstanding failures and the chosen defaults.
- [ ] A clean restart with the extension disabled restores native Pi behavior. Revert only the configuration entries introduced by this setup. Preserve user files, sessions, unrelated configuration and prior reports.

**Stop condition** — Once the local release gate passes and every optional feature has an explicit status, stop expanding the system. Revisit automation only when the measurements identify recurring friction that the current commands cannot address.

[Architecture](architecture.md) · [Background research](research.md)

## Validation gate · 28 December 2026

Stay in phase A. Follow [HANDOFF.md](HANDOFF.md) before implementing any commands. Require an observed failure and a matched recovery control before selecting a context policy.

Next isolate prior answer correctness from formatting at the same turn and effort. Compare Qwen low with the saved setting on live history. Then test independent Elixir cases with tool results in Pi. Defer implementation.

Completed the effort comparison, prior-answer intervention and synthetic Phoenix review. Next validate the Pi adapter and tool-result handling with an isolated, synthetic project. Compare one identical task before and after accumulated stale reads, native compaction and a fresh verified handoff. Record effective template controls, tool parse failures and time to verified result. Only test longer contexts or acceleration changes if this fails to explain the symptom. No implementation authorized in this phase.
