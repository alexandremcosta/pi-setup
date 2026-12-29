defmodule Shop.Orders.LineItem do
  use Ecto.Schema

  schema "line_items" do
    field :order_id, :integer
    field :product_id, :integer
    field :quantity, :integer
    field :unit_price_cents, :integer
    timestamps(type: :utc_datetime_usec)
  end
end
