Products need to be archived instead of deleted: `Shop.Catalog.archive_product(scope, id)` and `Shop.Catalog.restore_product(scope, id)`.

Business rules
- Admins only (`{:error, :forbidden}`); other organizations' products are not revealed. Both return `{:ok, product}`. The product has a field `archived_at` (nil when not archived).
- Archiving an archived product, or restoring an active one, succeeds with no further effect of any kind.
- Each real change is a user state change (actions "product.archived" / "product.restored") and is announced as a product update.
- An archived product no longer appears anywhere someone picks products to sell, buy or restock: the product list, search, the catalog page and the low-stock list. `Shop.Catalog.list_products(scope, include_archived: true)` still returns it.
- It cannot be ordered, edited or restocked: these return `{:error, :archived}` and change nothing.
- Reordering a past order (`Shop.Cart.reorder/2`) leaves archived products out and returns `{:ok, new_order, skipped_product_ids}`; if nothing is left it returns `{:error, :archived}` and creates nothing.
- History is unaffected: existing orders can still be paid, shipped and cancelled or reported on, and sales reports still include archived products.
- An open catalog page reflects archiving and restoring at once, respecting its current search term.
