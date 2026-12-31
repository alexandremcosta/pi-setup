# Fix quota boundary

**Context:** `Quota.admit?/2` in `quota.ex` uses `used <= limit`, so it admits a job when the quota is already full.

**Scope:** Change the comparison to `used < limit`.

**Constraints:** Keep the module and signature unchanged. Assume integer job counts. My search found no callers or tests.

**Acceptance checks** (after implementation):
- `admit?(0, 1)` → `true`
- `admit?(1, 1)` → `false`
- `admit?(2, 1)` → `false`
- `admit?(0, 0)` → `false`

Verify by loading `quota.ex` with `elixir` and asserting these cases.

*The plan file wasn't saved because writing is disabled.*
