defmodule Shop.Billing.LedgerEntry do
  use Ecto.Schema

  schema "ledger_entries" do
    field :org_id, :integer
    field :order_id, :integer
    field :account, :string
    field :kind, :string
    field :amount_cents, :integer
    timestamps(type: :utc_datetime_usec, updated_at: false)
  end
end
