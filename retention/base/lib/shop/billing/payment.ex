defmodule Shop.Billing.Payment do
  use Ecto.Schema

  schema "payments" do
    field :org_id, :integer
    field :order_id, :integer
    field :amount_cents, :integer
    field :status, :string, default: "captured"
    timestamps(type: :utc_datetime_usec)
  end
end
