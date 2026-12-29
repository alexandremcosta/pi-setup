defmodule Shop.Wallets.Wallet do
  use Ecto.Schema

  schema "wallets" do
    field :org_id, :integer
    field :user_id, :integer
    field :balance_cents, :integer, default: 0
  end
end
