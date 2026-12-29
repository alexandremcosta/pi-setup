defmodule Shop.Repo.Migrations.Wallets do
  use Ecto.Migration

  def change do
    create table(:wallets) do
      add :org_id, references(:organizations), null: false
      add :user_id, references(:users), null: false
      add :balance_cents, :integer, null: false, default: 0
    end

    create table(:transfers) do
      add :org_id, references(:organizations), null: false
      add :key, :string, null: false
      add :from_wallet_id, references(:wallets), null: false
      add :to_wallet_id, references(:wallets), null: false
      add :amount_cents, :integer, null: false
    end
  end
end
