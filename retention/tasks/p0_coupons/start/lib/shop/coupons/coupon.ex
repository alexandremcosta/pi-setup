defmodule Shop.Coupons.Coupon do
  use Ecto.Schema

  schema "coupons" do
    field :org_id, :integer
    field :code, :string
    field :percent, :integer
    field :max_uses, :integer
    field :expires_on, :date
  end
end
