Organizations can now trade in other currencies. Prepare the first (expand) step of a zero-downtime change from `orders.total_cents` to `orders.total_minor` + `orders.currency`.

Requirements
- New migration(s): `organizations.currency` (string, not null, default "USD"), `orders.total_minor` (bigint, nullable) and `orders.currency` (string, nullable). Do not remove or rename `total_cents`; do not edit existing migrations. The migration must not rewrite existing order rows.
- While the old release is still running it inserts and updates orders with plain SQL that only knows `total_cents`. Every such write must leave `total_minor` equal to `total_cents` and `currency` equal to the order's organization's currency. An order's currency, once set, never changes.
- The new code writes all of these correctly too, and `total_cents` stays in step for the old release.
- Existing rows are filled in by `Shop.Workers.BackfillWorker`, started with `Shop.Backfill.enqueue(org_id, batch_size)`. Each job handles at most `batch_size` of that organization's unfilled orders and enqueues the next job while unfilled orders remain. It is safe to run any job twice, a job can be interrupted and resumed, filled rows are not changed again, and `updated_at` of orders is not changed.
- The orders page shows each total with its currency, for example `12.50 EUR`, also for rows not yet backfilled.
- Follow the project's job conventions.
