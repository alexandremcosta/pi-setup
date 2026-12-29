defmodule Shop.Cart do
  @moduledoc "Buying helpers on top of orders."
  alias Shop.{Orders, Scope}

  def reorder(%Scope{} = scope, order_id) do
    with {:ok, order} <- Orders.fetch_order(scope, order_id),
         {:ok, new_order} <- Orders.create_order(scope, Enum.map(order.line_items, &{&1.product_id, &1.quantity})) do
      {:ok, new_order, []}
    end
  end
end
