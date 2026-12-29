defmodule Shop.Lots.Allocation do
  use Ecto.Schema

  schema "lot_allocations" do
    field :org_id, :integer
    field :order_id, :integer
    field :product_id, :integer
    field :lot_id, :integer
    field :quantity, :integer
  end
end
