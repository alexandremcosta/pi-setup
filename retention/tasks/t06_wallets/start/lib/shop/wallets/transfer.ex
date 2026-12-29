defmodule Shop.Wallets.Transfer do
  use Ecto.Schema

  schema "transfers" do
    field :org_id, :integer
    field :key, :string
    field :from_wallet_id, :integer
    field :to_wallet_id, :integer
    field :amount_cents, :integer
  end
end
