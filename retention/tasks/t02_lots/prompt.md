Implement expiry-based lot picking in `Shop.Lots`. The tables and schemas exist; the current functions are wrong.

`Shop.Lots.allocate(scope, order_id, lines, opts \\ [])` where `lines` is `[{product_id, quantity}]`
- The order must belong to the caller's organization, else `{:error, :not_found}`. Only lots of that organization are used.
- Every quantity must be a positive integer and `lines` non-empty, else `{:error, :invalid_quantity}`. A product listed several times needs the sum.
- A lot is usable when `expires_on` is nil or `expires_on >= today`; `today` is `opts[:today]`, default `Date.utc_today()`.
- Take from usable lots with the earliest `expires_on` first, lots without expiry last, ties by lower lot id.
- All or nothing: if any product cannot be covered, return `{:error, :out_of_stock}` and change nothing.
- On success decrease `remaining`, record allocations and return `{:ok, allocations}`: maps (or structs) with `:product_id`, `:lot_id`, `:quantity`, one per lot used, ordered by `product_id`, then pick order.
- If the order already has allocations, return them again (same order) and change nothing, whatever `lines` says. This also holds for concurrent calls.
- Concurrent calls never take more from a lot than it has, and never deadlock.

`Shop.Lots.release(scope, order_id)` returns every allocated unit to the lot it came from and removes the order's allocations. Returns `{:ok, units_returned}`; a second call returns `{:ok, 0}`. Unknown or foreign order: `{:error, :not_found}`. Afterwards the order can be allocated again.
