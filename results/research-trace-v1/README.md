# Native research · Claude Code 2.1.358 · 31 December 2026

[Startup control](../research-startup-v1/README.md) identified the Pro opt-in. The [runtime probe](../../scripts/research_trace.py) submitted the same public question with fallback explicitly forbidden. Each directory contains arguments, filtered events without identity fields, and the last result. The CLI exited zero on all five calls. These are repeated diagnostics on one question.

| Attempt | Result |
| --- | --- |
| skill | Adding Skill alone left Workflow absent |
| split | Separate tool arguments made no difference |
| plain | Removing restricted mode with settings sources empty made no difference |
| opus | Changing from Sonnet to Opus made no difference |
| optin-enable | Per-call enableWorkflows true with the original tools registered deep-research and launched Workflow |

The [successful trace](optin-enable/events.jsonl) shows a task start, progress, notification and two final result events. Total elapsed time was 241.36 seconds. The last event's duration covers only a fraction of the call. Both events show the same cumulative estimate of $3.0659342. Count it once. This is a CLI estimate, not a bill. The [report](optin-enable/report.md) links both versions and states limitations. Top-level tool discovery omitted WebFetch even though the report describes fetching. The trace does not prove which pages workers opened.

The [Pi helper](../../scripts/pi_deep_research.py) checks registration, invocation, task completion and final result before creating a report exclusively. The probe retained notification type only, so the stricter completion check requires a separate live check. The [offline tests](../../scripts/test_pi_deep_research.py) simulate incomplete and failed runs and multiple results.

The installed helper passed the separate [live check](../research-helper-v1/report.md) on the same question, exiting zero and saving the report. Pi selection remains untested.
