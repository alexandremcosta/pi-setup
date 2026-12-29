defmodule Shop.Returns.Return do
  use Ecto.Schema

  schema "returns" do
    field :org_id, :integer
    field :order_id, :integer
    field :refund_cents, :integer
    timestamps(type: :utc_datetime_usec, updated_at: false)
  end
end
