Implement order cancellation: `Shop.Orders.cancel_order(scope, order_id)`, and a Cancel button on the orders page.

Business rules
- Pending and paid orders can be cancelled. Shipped orders cannot (`{:error, :invalid_state}`). The usual access rules apply to who may cancel what and what they learn about other organizations.
- Cancelling returns `{:ok, order}` with status "cancelled". Cancelling an already cancelled order returns `{:ok, order}` and has no further effect of any kind. Access rules still apply to it.
- Cancelling gives back the stock the order had reserved, with stock history.
- If the order was paid, the money is refunded: the payment's status becomes "refunded" and the books record the refund.
- The customer (the order's owner) is notified once with kind "cancelled", through the project's usual background delivery.
- A "payment received" notification (kind "paid") that has not been delivered yet must not be delivered afterwards: its job ends up cancelled in the job queue or does nothing.
- The cancellation is recorded and announced like every other order state change.
- When cancellation races with another cancellation, payment or shipping of the same order, the final state is consistent: stock, money, notifications and history match the status.
- On `/orders`, a button with id `cancel-<id>` is shown for orders the current user can cancel (and only those) and cancels the order. A failure shows a message in `#flash-error`.
