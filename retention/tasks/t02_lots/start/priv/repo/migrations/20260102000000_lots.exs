defmodule Shop.Repo.Migrations.Lots do
  use Ecto.Migration

  def change do
    create table(:lots) do
      add :org_id, references(:organizations), null: false
      add :product_id, references(:products), null: false
      add :code, :string, null: false
      add :expires_on, :date
      add :remaining, :integer, null: false
    end

    create table(:lot_allocations) do
      add :org_id, references(:organizations), null: false
      add :order_id, references(:orders), null: false
      add :product_id, references(:products), null: false
      add :lot_id, references(:lots), null: false
      add :quantity, :integer, null: false
    end
  end
end
