defmodule Shop.Reports do
  @moduledoc "Read-only reporting queries, scoped to one organization."
  import Ecto.Query
  alias Shop.{Repo, Scope}
  alias Shop.Catalog.Product
  alias Shop.Inventory.StockItem
  alias Shop.Orders.{LineItem, Order}

  @doc "Units and revenue per product over paid and shipped orders."
  def sales_by_product(%Scope{org_id: org_id}) do
    Repo.all(
      from l in LineItem,
        join: o in Order, on: o.id == l.order_id,
        join: p in Product, on: p.id == l.product_id,
        where: o.org_id == ^org_id and o.status in ["paid", "shipped"],
        group_by: [p.id, p.sku],
        order_by: [asc: p.sku],
        select: %{
          sku: p.sku,
          units: type(sum(l.quantity), :integer),
          revenue_cents: type(sum(l.quantity * l.unit_price_cents), :integer)
        }
    )
  end

  @doc "Products with available stock below `threshold`, for the restocking screen."
  def low_stock(%Scope{org_id: org_id}, threshold) do
    Repo.all(
      from p in Product,
        left_join: s in StockItem, on: s.product_id == p.id and s.org_id == p.org_id,
        where: p.org_id == ^org_id and is_nil(p.archived_at) and coalesce(s.on_hand, 0) - coalesce(s.reserved, 0) < ^threshold,
        order_by: [asc: p.sku],
        select: %{sku: p.sku, available: coalesce(s.on_hand, 0) - coalesce(s.reserved, 0)}
    )
  end
end
