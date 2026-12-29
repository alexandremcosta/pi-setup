defmodule Shop.Inventory.Movement do
  @moduledoc """
  Append-only history of stock changes. `kind` is one of "received", "reserved",
  "released", "shipped" or "returned". `quantity` is always positive.
  """
  use Ecto.Schema

  schema "inventory_movements" do
    field :org_id, :integer
    field :product_id, :integer
    field :order_id, :integer
    field :kind, :string
    field :quantity, :integer
    timestamps(type: :utc_datetime_usec, updated_at: false)
  end
end
