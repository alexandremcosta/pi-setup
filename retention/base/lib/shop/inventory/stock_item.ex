defmodule Shop.Inventory.StockItem do
  use Ecto.Schema

  schema "stock_items" do
    field :org_id, :integer
    field :product_id, :integer
    field :on_hand, :integer, default: 0
    field :reserved, :integer, default: 0
    timestamps(type: :utc_datetime_usec)
  end
end
