# Native Phoenix under Safehouse · 31 December 2026

[Final evidence](attempt-4/run.log) · [Driver](../../scripts/safehouse_phoenix.py). From repo root use caffeinate -i python3 scripts/safehouse_phoenix.py PATH_TO_SAFEHOUSE_SH with the pinned v0.14.0 release. Each attempt renders the Pi profile and applies it directly with sandbox-exec to native commands in a fresh synthetic project. No model or Pi session. Package versions are resolved live. Temporary directories are removed on exit.

1. Read-only grants for the two installed runtimes alone failed at shell directory traversal.
2. Metadata access on their ancestors fixed startup. OTP could not discover system CA certificates.
3. Explicit Homebrew CA bundle for OTP and Hex preserved TLS verification and allowed a cold download, compilation and Phoenix HTTP test.
4. Repeated with negative controls. Both tests passed. A child curl reached Bandit on the selected loopback port. Elixir received EPERM for a fake home file and a second listening TCP port. Project including dependencies and build used 9,944 KiB, disposable state 6,232 KiB by du -sk. These figures exclude pre-existing tools and the launcher.

The test starts a supervised Phoenix endpoint under ExUnit. It does not run mix phx.server, live reload, mise shims, a database or a real checkout. No host PostgreSQL requests. The port was allocated before policy generation. No LAN filtering or comprehensive host isolation established. Broad inherited grants still require review before deployment.
