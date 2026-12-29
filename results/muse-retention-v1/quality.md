# Code quality notes (reviewer: Claude)

## Pilot p0 (authors known while reading, not blind)
- muse low: good. Correct lock order, events after commit. Nits: deeply nested case/cond, a nil check for a non-null max_uses.
- muse high: fair. Two unused-variable warnings, dead nil/limit clauses, mixes String.downcase with SQL lower.
- qwen4 high: fair. Well structured, but `fragment("lower(c0.code)...")` depends on Ecto's internal binding alias. Needed two repair turns.

## Scored run (29 December 2026)
16 patches read under anonymous names, grades written after unblinding. Only partly blind: task outcomes per model were known. One reviewer's judgement.

| Task | Qwen4 patches | Muse patch |
|---|---|---|
| t01 pagination | B fair (fallback signing secret, very long) | fair (unsigned cursor, very long) |
| t02 lots | A good | - |
| t03 proration | A fair (reimplements sum, unneeded string keys) | - |
| t04 LiveView | A fair (hardcoded statuses, try/rescue); C fair (hand-written patch attributes) | not passing |
| t05 export | none passing | fair, borderline poor (`rescue _` swallows errors, dead clauses) |
| t06 wallets | C good | fair (repeated conflict checks, rescue in transaction) |
| t07 cancel | A good | - |
| t08 returns | A good; C good | fair (one large function, duplicates Inventory, unscoped sums) |
| t09 archive | A good; C fair (subscribes on static mount) | fair (per-line query, `++` in reduce, static-mount subscribe) |

Qwen4: 6 good, 5 fair. Muse: 0 good, 5 fair. No rescue was graded poor, so no rescue is discounted. If t05 were graded poor, the frozen result would be 2 to 1 and unchanged.
