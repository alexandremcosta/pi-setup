defmodule Shop.Repo.Migrations.Returns do
  use Ecto.Migration

  def change do
    create table(:returns) do
      add :org_id, references(:organizations), null: false
      add :order_id, references(:orders), null: false
      add :refund_cents, :integer, null: false
      timestamps(type: :utc_datetime_usec, updated_at: false)
    end

    create table(:return_lines) do
      add :return_id, references(:returns), null: false
      add :line_item_id, references(:line_items), null: false
      add :quantity, :integer, null: false
    end

    create table(:idempotency_keys) do
      add :org_id, references(:organizations), null: false
      add :operation, :string, null: false
      add :key, :string, null: false
      add :result_id, :bigint
    end

    create unique_index(:idempotency_keys, [:org_id, :operation, :key])
  end
end
