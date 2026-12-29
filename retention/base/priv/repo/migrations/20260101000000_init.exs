defmodule Shop.Repo.Migrations.Init do
  use Ecto.Migration

  def up do
    create table(:organizations) do
      add :name, :string, null: false
      timestamps(type: :utc_datetime_usec)
    end

    create table(:users) do
      add :org_id, references(:organizations), null: false
      add :email, :string, null: false
      add :role, :string, null: false, default: "member"
      timestamps(type: :utc_datetime_usec)
    end

    create table(:products) do
      add :org_id, references(:organizations), null: false
      add :sku, :string, null: false
      add :name, :string, null: false
      add :price_cents, :integer, null: false
      timestamps(type: :utc_datetime_usec)
    end

    create unique_index(:products, [:org_id, :sku])

    create table(:stock_items) do
      add :org_id, references(:organizations), null: false
      add :product_id, references(:products), null: false
      add :on_hand, :integer, null: false, default: 0
      add :reserved, :integer, null: false, default: 0
      timestamps(type: :utc_datetime_usec, default: fragment("now()"))
    end

    create unique_index(:stock_items, [:org_id, :product_id])

    create table(:orders) do
      add :org_id, references(:organizations), null: false
      add :user_id, references(:users), null: false
      add :status, :string, null: false, default: "pending"
      add :total_cents, :integer, null: false, default: 0
      timestamps(type: :utc_datetime_usec)
    end

    create index(:orders, [:org_id, :inserted_at])

    create table(:line_items) do
      add :order_id, references(:orders, on_delete: :delete_all), null: false
      add :product_id, references(:products), null: false
      add :quantity, :integer, null: false
      add :unit_price_cents, :integer, null: false
      timestamps(type: :utc_datetime_usec)
    end

    create table(:inventory_movements) do
      add :org_id, references(:organizations), null: false
      add :product_id, references(:products), null: false
      add :order_id, references(:orders)
      add :kind, :string, null: false
      add :quantity, :integer, null: false
      timestamps(type: :utc_datetime_usec, updated_at: false)
    end

    create table(:payments) do
      add :org_id, references(:organizations), null: false
      add :order_id, references(:orders), null: false
      add :amount_cents, :integer, null: false
      add :status, :string, null: false, default: "captured"
      timestamps(type: :utc_datetime_usec)
    end

    create unique_index(:payments, [:order_id])

    create table(:ledger_entries) do
      add :org_id, references(:organizations), null: false
      add :order_id, references(:orders), null: false
      add :account, :string, null: false
      add :kind, :string, null: false
      add :amount_cents, :integer, null: false
      timestamps(type: :utc_datetime_usec, updated_at: false)
    end

    create table(:notifications) do
      add :org_id, references(:organizations), null: false
      add :user_id, references(:users), null: false
      add :order_id, references(:orders), null: false
      add :kind, :string, null: false
      timestamps(type: :utc_datetime_usec, updated_at: false)
    end

    create unique_index(:notifications, [:order_id, :kind])

    create table(:audit_entries) do
      add :org_id, references(:organizations), null: false
      add :user_id, references(:users), null: false
      add :action, :string, null: false
      add :subject_type, :string, null: false
      add :subject_id, :bigint, null: false
      timestamps(type: :utc_datetime_usec, updated_at: false)
    end

    Oban.Migration.up()
  end

  def down, do: raise("irreversible")
end
