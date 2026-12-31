# Combined Pi pilot · 31 December 2026

[Launcher](../../scripts/pi_safe.py) · [guide](../../scripts/pi_safe_help.md) · [relay](../../scripts/pi_safe_relay.py). Synthetic only. From the repo root use caffeinate -i python3 -B scripts/pi_safe.py PATH_TO_SAFEHOUSE_SH with the pinned v0.14.0 script. Each run creates a temporary project below the repo and disposable state in /private/tmp. No everyday Pi profile changes. The generated policy for a neutral workdir is narrowed before allowing the fixture. Separate server and client policies.

- [Attempt 1](attempt-1/run.log) stopped before PostgreSQL startup due to a port variable collision.
- [Attempt 2](attempt-2/run.log) ran the Phoenix and Postgrex tests, then Pi 1.12.0 with Muse low. The system prompt included pi-help. Muse invoked it, inspected the fixture, identified the synthetic database and ran mix deps.get and mix test. The original logger truncated commands and final text and did not capture test assertions from the agent tool output.
- [Attempt 3](attempt-3/run.log) tests recovery from a synthetic inaccessible symlink. Checks scan tool results for denial, a database query and the test summary. This is a different task in the same fixture, not an independent benchmark.

The pilot uses an expiring per-run relay credential, a fixed upstream chat endpoint and a 12-request ceiling. The host oMLX key stays outside Pi. No auth changes.

Limitations include a prebuilt test fixture, Bash only, local trust inside the disposable cluster, inherited system read grants, no LAN egress filtering and no proof for real checkout secrets or host IPC. Model-generated commands run under sandbox-exec. Only the launcher and synthetic setup are being evaluated. This is not a general-purpose wrapper for private repositories.

Attempt 3 passed. Muse tried the denied path once, used psql to verify the database and got two passing tests. The request explicitly asked for a fallback. Unprompted recovery remains unverified.
