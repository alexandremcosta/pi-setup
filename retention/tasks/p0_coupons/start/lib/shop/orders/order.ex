defmodule Shop.Orders.Order do
  use Ecto.Schema

  schema "orders" do
    field :org_id, :integer
    field :user_id, :integer
    field :status, :string, default: "pending"
    field :total_cents, :integer, default: 0
    field :coupon_id, :integer
    has_many :line_items, Shop.Orders.LineItem
    timestamps(type: :utc_datetime_usec)
  end
end
