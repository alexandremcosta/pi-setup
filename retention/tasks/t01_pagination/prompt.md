Order history pagination loses and repeats orders. Implement `Shop.Orders.page_orders(scope, opts \\ [])` correctly.

Requirements
- Orders of the caller's organization, newest first: `inserted_at` descending, then `id` descending. Many orders can share the same `inserted_at`.
- Options: `:limit` (default 20; values below 1 behave as 1, above 100 as 100), `:status` (only that status), `:after` (a `next_cursor`: the page of older orders that follows it), `:before` (a `prev_cursor`: the page of newer orders that immediately precedes it). `:after` and `:before` are never passed together. A nil option means absent.
- Returns `{:ok, %{entries: [order], next_cursor: cursor | nil, prev_cursor: cursor | nil}}`. Entries are always newest first, also for `:before`.
- `next_cursor` is non-nil exactly when matching orders older than the last entry exist. `prev_cursor` is non-nil exactly when matching orders newer than the first entry exist.
- Cursors are opaque strings. Any string that is not a cursor this function produced, including a truncated or garbled one, gives `{:error, :invalid_cursor}` and never raises.
- Orders created between two page requests never cause an already returned order to be returned again or an older order to be skipped.
