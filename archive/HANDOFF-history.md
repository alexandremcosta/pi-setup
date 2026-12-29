# Handoff history (superseded)

# Current state · 29 December 2026 · decision: Muse default, Qwen4 second attempt

head2head-v1 complete ([report](../results/head2head-v1/report.md)): 7/10 each, Muse 5.8x faster on the complex ten. Installed: muse low default, qwen4 high available, both 131k context. Model switching in a Pi session verified. No experiment running. No weights deleted. Open: watch long sessions (a cold 128k Muse prefill takes 12 minutes) and real-project quality. Sections below are history.

# Current state · 29 December 2026 · decision final: Qwen4 only

Rerun complete ([benchmarks](../benchmarks.md)): Muse has no unique wins, so it is out of the Pi profile. Pi: qwen4 high, 131k context, 32k output. Weights not deleted; waiting for Alex's confirmation. No experiment running. Possible later work: faster or smaller Qwen4 (PLE is read from SSD), long-session behaviour. Sections below are history.

# Current state · 29 December 2026 · experiment finished, Pi installed

muse-retention-v1 is complete: frozen rule says keep Muse (3 Muse-only to 1). By final-code correctness it would be 1 to 0 and Muse would go. See [benchmarks.md](../benchmarks.md). Pi is set up per [plan.md](../plan.md): qwen4 high default, muse low manual. No weights deleted.

Next: discuss with Alex a faster rerun without the 8,192 output cap. Do not start it before that. Sections below are history.

# Current state · 28 December 2026 · muse-retention-v1 running

Alex approved macOS sandbox-exec (not a VM) and replacing the existing Pi setup (still back it up; no weight deletion without confirmation). Harness, 10 tasks plus pilot, and validation (start fails, reference passes 3x) are done. Protocol: [muse-retention-test.md](../muse-retention-test.md), FROZEN after the pilot (Muse low). Scored run started; rerun the main command to resume. Do not edit files listed in frozen.json.

Next: let `caffeinate -i python3 -B scripts/retention_run.py main` finish, then `python3 -B scripts/retention_score.py`, quality review in results/muse-retention-v1/quality.md, update docs, set up Pi. Progress: retention/progress.log (tailed in the Rex pane "muse-progress"). Sections below predate this.

# Current state · 28 December 2026 · runner decision pending

Alex has authorized running the muse-retention experiment and then setup. No scored inference yet, nothing installed. Waiting on where to run model-written code: Apple container (not installed), macOS sandbox-exec with the host Elixir 1.20 and PostgreSQL (needs Alex to relax the VM/container rule), or other. Checked: Pi 1.12.0, macOS 27.0.1, 22 GiB free, Pi file tools accept absolute paths, so a working directory does not confine them. The section below predates this.

# Architecture selected · 28 December 2026

The requested architecture evaluation is complete. No benchmark is running. Implementation has not started. Follow [architecture.md](../architecture.md) and [plan.md](../plan.md) when Alex asks to set it up.

Pi coordinates and implements. Qwen4 high is primary and Muse low is available explicitly. Claude CLI handles research or planning, Codex CLI handles review. Each writes Markdown and exits. Pi reads the report. No extension, routing layer, container, cloud exchange test or further benchmark is needed for this decision.

Pi 1.12.0 is installed globally via npm. The experiments used temporary profiles. Personal Pi configuration and permanent oMLX settings remain unchanged. No container was installed.

Both models passed all branches of the longer orders and refunds cases. See [scores](../results/pi-long-v1/score.txt), [limitations](../benchmarks.md) and [research](../research.md). The original drift remains unexplained. No automatic reset threshold or production patch success rate was established.

Offline scorers run from the project root with python3 -B scripts/long_score.py, scripts/pi_score.py, scripts/compare.py or scripts/summarize.py. Keep prior raw results intact. Earlier plans and handoffs are in archive/ and superseded.

> Note, 28 Dec 2026 21:05 (run still in progress): the frozen pass rule rejects any attempt with a length stop (8192 output cap), even when the final code passes all hidden tests (so far t01 B, t04 A, t08 A, t09 A). Score by the frozen rule and report a sensitivity reading by final-code correctness next to it. Do not change the rule or edit fingerprinted files.

> Alex, 28 Dec 2026: let the current run finish unchanged. Tomorrow, discuss improving the test (faster, no artificial 8192 output limit). Real projects are complex, so the setup must not carry that limit. Do not start a new run before that discussion; also check the Pi config does not impose it.

> 29 Dec 2026: rerun prepared, not started: [muse-retention-v2-cap.md](../muse-retention-v2-cap.md). Start only when Alex says so.

> 29 Dec 2026: Alex needs 64k context, ideally 128k. Pi profile now 131072 qwen4 / 65536 muse, max output 32768; probes in results/context-probe-v1/. v2 rerun updated to match; started on Alex's request (resume: caffeinate -i python3 -B scripts/cap_rerun.py main). Do not edit fingerprinted files.

> 29 Dec 2026: Muse restored to Pi (default still qwen4). head2head-v1 running: head2head.md, resume with caffeinate -i python3 -B scripts/head2head.py main. Afterwards: blind, grade into results/head2head-v1/grades.json before reading blind/map.json, score.
