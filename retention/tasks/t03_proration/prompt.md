Invoices and partial refunds are off by cents. Rewrite `Shop.Pricing`. All amounts are integer cents and must be exact for amounts up to 10^15.

`Shop.Pricing.invoice(lines, discount_cents, tax_bp)`
- `lines` is a list of `%{id: integer, quantity: positive integer, unit_price_cents: non-negative integer}` with unique ids. `tax_bp` is the tax rate in basis points (825 = 8.25%), a non-negative integer.
- `discount_cents` must be between 0 and the gross total inclusive, else `{:error, :invalid_discount}`.
- Returns `{:ok, rows}` in the order of the input lines, each `%{id, quantity, gross, discount, net, tax, total}` with `gross = quantity * unit_price_cents`, `net = gross - discount`, `total = net + tax`.
- The discount is split across lines in proportion to `gross` using the largest remainder method: each line first gets the floor of its exact share, then the leftover cents go one each to the lines with the largest fractional remainders, ties to the lower id. The line discounts sum to `discount_cents`.
- The tax is computed once on the sum of `net`, rounded half up, then split across lines in proportion to `net` by the same method.
- If every basis amount is zero, every share is zero.

`Shop.Pricing.refund(row, already_refunded_quantity, quantity)` takes one row from `invoice/3`
- Returns `{:ok, cents}` to refund for `quantity` more units of that line.
- After any sequence of refunds covering `k` units in total, the refunded sum is exactly `floor(row.total * k / row.quantity)`.
- `{:error, :invalid_quantity}` unless `quantity >= 1`, `already >= 0` and `already + quantity <= row.quantity`.
