# Guarded Pi cloud bridge · 31 December 2026

Alex chose a host bridge over putting a Claude token inside Pi's sandbox. See [how it works](../../scripts/pi_guard/README.md#cloud-bridge). Versions: Claude Code 2.1.358, codex-cli 0.180.0.

## Checked

Synthetic repositories, through the real launcher and Pi's RPC bash, without local inference:

- `claude-ask` plan and research modes and `codex-review --uncommitted` returned reports and found a planted bug.
- `--commit` and `--base HEAD~1` returned reports through the installed launcher, run on this repository.
- The reviewer policy denies `.env`, a symlink leading outside the project, other projects, the Codex login (under the Claude-side policy, without the Codex exception), project writes, direct HTTPS and local oMLX.
- Closing the client connection or the launcher's exit stack stops the host process and removes its temporary home. A wrong token gets 403. `-x` as a base branch gets 400.
- Inside Pi, `.git` can no longer be renamed (which would have replaced protected hooks and config), while add and commit still work.
- `pi --guard-check` in one private project and the [Mix smoke test](../../scripts/pi_guard/smoke.py) passed.

## Codex review of the bridge itself

Fixed: the guard check could rename a real `.git`; failed reviews returned the raw Codex transcript; an active task could outlive the launcher.

Open, accepted as limits of this design:

- No host confirmation per cloud call. Any sandboxed process can use the bridge.
- A Codex review can read and write `~/.codex/auth.json` and reach public HTTPS.

## Not checked

Codex token refresh through the linked `auth.json`, a review of a private project's changes, long reviews near the 30 minute limit, and Muse choosing to call these commands on its own.
