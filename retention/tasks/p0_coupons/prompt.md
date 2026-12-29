Implement `Shop.Coupons.redeem(scope, order_id, code)` which applies a percentage coupon to an order.

Requirements
- The order must be the caller's to manage and pending: `{:error, :not_found}`, `{:error, :forbidden}`, `{:error, :invalid_state}` as usual.
- Codes are matched case-insensitively within the organization; unknown code: `{:error, :invalid_coupon}`. A coupon past `expires_on` (before today) is `{:error, :expired}`.
- A coupon can be used on at most `max_uses` orders in total (`{:error, :used_up}`). An order takes one coupon (`{:error, :already_applied}` for a different one). Redeeming the same coupon on the same order again succeeds without any effect.
- The new total is the old total minus `percent` of it, the discount rounded down to whole cents. Returns `{:ok, order}`.
- Concurrent redemptions never exceed `max_uses`.
- It is a user state change (action "order.discounted") and the order is announced as updated, following the project's conventions.
