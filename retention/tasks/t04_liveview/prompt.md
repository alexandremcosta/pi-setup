Make the orders page (`/orders`) filterable and live.

Requirements
- The status filter lives in the URL: `/orders?status=paid`. No parameter, or a value that is not an order status, shows all orders.
- Links with ids `filter-all`, `filter-pending`, `filter-paid`, `filter-shipped` and `filter-cancelled` change the filter with a live patch (the LiveView process is not remounted).
- The list `#orders` shows the caller's organization's orders matching the filter, newest first (`inserted_at`, then `id`, descending). Each row keeps DOM id `orders-<id>`.
- The page updates when orders are created or change anywhere in the organization: a new matching order appears at its correct position; an order that stops matching disappears; one that starts matching appears at its correct position; a changed row is updated where it is. Events from other organizations never show up.
- A connected page is subscribed to the organization's order events exactly once, however often the filter changes.
- The Pay button keeps working. If paying fails, show a message in an element with id `flash-error` and keep the page usable.
