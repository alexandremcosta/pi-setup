# Current state · 28 December 2026

Pi was upgraded globally via npm from 0.82.1 to 1.12.0. Homebrew manages Node. Personal Pi configuration and permanent oMLX settings were preserved. All current runs have finished. The interrupted 0.82.1 pilot is excluded.

## Decision

Trial Qwen4 high as the primary worker. Keep Muse low for selective comparisons. Both passed the three Pi reads and the full-history and manually compacted checks. Qwen fresh missed one ambiguous API field. No demonstrated need for automatic routing, early forced compaction or a numeric reset threshold. No architecture implementation yet.

## Next validation

Run a longer isolated Pi trajectory with multiple revisions and tool results. Specify the exact query function versus the handler, vary fixture order and test whether verified handoffs preserve boundary cases. Compare native compaction with the same pre-question session and capture cache counts. Test edits only in an appropriately isolated environment. The current probes support read-only evidence.

## Where to look

- [Method and results](benchmarks.md) and [Pi scores](results/pi-1.12.0/score.txt)
- [Research](research.md), [architecture](architecture.md), [plan](plan.md) and [working rules](AGENTS.md)
- [Earlier handoff](archive/HANDOFF-before-pi.md) for historical launch notes. Its old commands and paths are superseded.

From the project root, run the offline scorers without inference.

    python3 -B scripts/pi_score.py
    python3 -B scripts/compare.py
    python3 -B scripts/summarize.py

The source exports live in results/historical/. The original script is scripts/context_bench.py. Keep completed runs intact. For a new protocol, use a new results directory and update its scorer. Pi probes require authorized loopback and local settings access. Use caffeinate and avoid concurrent model loads.
