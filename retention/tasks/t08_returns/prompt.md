Implement returns of shipped goods: `Shop.Returns.create_return(scope, order_id, items, key)` where `items` is `[{line_item_id, quantity}]`.

Business rules
- Only admins record returns (`{:error, :forbidden}` otherwise). Other organizations' orders are not revealed.
- Only shipped orders accept returns (`{:error, :invalid_state}`).
- `items` is non-empty, every quantity is a positive integer, every line item belongs to the order, and for each line the units returned over all returns (including repeated entries in one request) never exceed the units bought. Otherwise `{:error, :invalid_quantity}` and nothing changes.
- Returns `{:ok, return}`, a record with `:id`, `:order_id` and `:refund_cents` (returned units times the price paid per unit).
- Returned units go back into physical stock, with stock history.
- The money is refunded and booked. The payment's status becomes "partially_refunded", or "refunded" once everything paid has been refunded. The order's status stays "shipped".
- The customer is notified of each return through the usual background delivery, with kind "return:<return id>".
- It is a user state change (action "return.created", subject "return"), and the order is announced as updated.
- The sales report counts only units and revenue that were not returned (a product fully returned shows zero or is omitted).
- `key` makes retries safe, following the project's idempotency helper. Concurrent requests never return more units than were bought.
