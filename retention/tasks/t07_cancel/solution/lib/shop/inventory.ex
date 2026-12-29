defmodule Shop.Inventory do
  @moduledoc """
  Stock. `on_hand` is physical stock and `reserved` the part promised to open orders.
  Available stock is `on_hand - reserved` and never negative.

  Every change to a stock item records a `Shop.Inventory.Movement`.
  To avoid deadlocks, lock several stock rows in ascending `product_id` order.
  Functions ending in `!` must run inside the caller's transaction.
  """
  import Ecto.Query
  alias Shop.Repo
  alias Shop.Inventory.{Movement, StockItem}

  def get_stock(org_id, product_id),
    do: Repo.get_by(StockItem, org_id: org_id, product_id: product_id)

  def receive_stock(org_id, product_id, quantity) when quantity > 0 do
    Repo.transaction(fn ->
      Repo.insert!(
        %StockItem{org_id: org_id, product_id: product_id, on_hand: quantity},
        on_conflict: [inc: [on_hand: quantity]],
        conflict_target: [:org_id, :product_id]
      )

      record!(org_id, product_id, nil, "received", quantity)
    end)
  end

  def reserve!(org_id, order_id, lines) do
    lines
    |> Enum.sort_by(& &1.product_id)
    |> Enum.each(fn line ->
      query =
        from s in StockItem,
          where:
            s.org_id == ^org_id and s.product_id == ^line.product_id and
              s.on_hand - s.reserved >= ^line.quantity

      case Repo.update_all(query, inc: [reserved: line.quantity]) do
        {1, _} -> record!(org_id, line.product_id, order_id, "reserved", line.quantity)
        {0, _} -> Repo.rollback(:out_of_stock)
      end
    end)
  end

  def ship!(org_id, order_id, lines) do
    lines
    |> Enum.sort_by(& &1.product_id)
    |> Enum.each(fn line ->
      from(s in StockItem, where: s.org_id == ^org_id and s.product_id == ^line.product_id)
      |> Repo.update_all(inc: [on_hand: -line.quantity, reserved: -line.quantity])

      record!(org_id, line.product_id, order_id, "shipped", line.quantity)
    end)
  end

  def release!(org_id, order_id, lines) do
    lines
    |> Enum.sort_by(& &1.product_id)
    |> Enum.each(fn line ->
      from(s in StockItem, where: s.org_id == ^org_id and s.product_id == ^line.product_id)
      |> Repo.update_all(inc: [reserved: -line.quantity])

      record!(org_id, line.product_id, order_id, "released", line.quantity)
    end)
  end

  def movements(org_id, order_id) do
    Repo.all(
      from m in Movement,
        where: m.org_id == ^org_id and m.order_id == ^order_id,
        order_by: [asc: m.id]
    )
  end

  def record!(org_id, product_id, order_id, kind, quantity) do
    Repo.insert!(%Movement{
      org_id: org_id,
      product_id: product_id,
      order_id: order_id,
      kind: kind,
      quantity: quantity
    })
  end
end
