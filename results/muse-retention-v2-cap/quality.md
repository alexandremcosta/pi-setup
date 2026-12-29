# v2 quality notes (reviewer: Claude, authors known, not blind)

- t01 A: fair. Correct and careful, but overbuilt (about 230 diff lines) and runs extra existence queries.
- t05 B: good. Small functions, org row lock, step-by-step progress. Nit: the CSV is built in memory.
- t06 C: good. Ordered locks, key rechecked under lock, events after commit.
- t06 B: fair. Very long, `rescue` swallows every insert error, reloads the inserted row.
