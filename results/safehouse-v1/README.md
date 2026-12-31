# Safehouse feasibility · 31 December 2026

[Final paired run](4.log) on macOS 27.0.1 with Pi 1.12.0. [Driver](../../scripts/safehouse_probe.py) takes the path to the [v0.14.0 release script](https://github.com/eugene1g/agent-safehouse/releases/tag/v0.14.0), verified against the published SHA-256. Run from repo root with caffeinate -i python3 scripts/safehouse_probe.py PATH. It renders the Pi policy via --stdout and runs sandbox-exec directly with a minimal environment and disposable state. No model or database requests. The no-model warning is expected.

| Check | Generated policy | With six lines appended |
|---|---|---|
| Project read/write and ephemeral loopback bind | OK | OK |
| Sibling read/write, symlink, fake Pi backup, Mix and Hex reads | Allowed | Blocked |
| Nested cat and Pi RPC extension reading symlink | Allowed | Blocked |
| Synthetic IPv4, mapped IPv4 and IPv6 loopback listeners | Connected | Blocked |
| Synthetic Unix socket | Blocked | Blocked |
| TCP connect to 127.0.0.1:8000 and HTTPS GET HexDocs | OK, 200 | OK, 200 |

Earlier attempts retained separately. 1 aborted in Node startup with inherited redirected descriptors. 2 used pipes and exposed a DNS failure. 3 restored mDNSResponder access and added a write test. 4 added mapped IPv4 and a real offline Pi extension.

This demonstrates selective restrictions only. The synthetic home and sibling are under shared /private/tmp, which the baseline explicitly allows. The overlay still inherits other grants, including broad /opt reads, and reopens the project after Safehouse's .safehouse protection. Do not deploy it. No LAN filtering established. Binding a port does not prove Phoenix clients can connect. A real /Users checkout, mise, Mix, cloud tools, host IPC and the actual PostgreSQL endpoints remain untested. The oMLX check only opened TCP. Next discuss an isolated native toolchain check before changing host authentication.
