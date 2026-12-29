defmodule Shop.Cart do
  alias Shop.{Catalog, Orders, Scope}

  def reorder(%Scope{} = scope, order_id) do
    with {:ok, order} <- Orders.fetch_order(scope, order_id) do
      {skipped, kept} =
        Enum.split_with(order.line_items, fn l ->
          {:ok, p} = Catalog.fetch_product(scope, l.product_id)
          p.archived_at != nil
        end)

      if kept == [] do
        {:error, :archived}
      else
        with {:ok, new} <- Orders.create_order(scope, Enum.map(kept, &{&1.product_id, &1.quantity})),
             do: {:ok, new, skipped |> Enum.map(& &1.product_id) |> Enum.uniq()}
      end
    end
  end
end
