defmodule Shop.Repo.Migrations.TransferKey do
  use Ecto.Migration

  def change do
    create unique_index(:transfers, [:org_id, :key])
  end
end
