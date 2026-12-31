# Native CLI smoke checks · 31 December 2026

[Probe](../../scripts/native_modes_smoke.py) run directly under caffeinate, one disposable Git fixture per call. Pi 1.12.0 was version-checked only. No generated program ran. Each directory contains the exact arguments, diff, exit status, timing, report and diagnostics. All exited zero with the same tracked diff and no new files in Git status.

| CLI | Seconds | Outcome |
| --- | ---: | --- |
| [Claude Code 2.1.358 plan](plan/report.md) | 12.6 | Identified the equality bug and gave boundary checks on stdout. File writing disabled. |
| [Codex 0.180.0 review](review/report.md) | 15.4 | Correctly flagged quota.ex line 3. Diagnostics confirm read-only sandbox. Tidewave was omitted at startup. |
| [Claude Code 2.1.358 research](research/report.md) | 8.7 | Native workflow unconfirmed and reported unavailable. Ordinary search gave the correct answer per [HexDocs](https://hexdocs.pm/elixir/Enum.html#take/2) using snippets. |

One case per command tests unattended output only. Git status cannot establish full isolation. The narrower web-only instruction removes Agent and Workflow from the probe's tool list and was not separately tested. No comparison of quality or performance.
