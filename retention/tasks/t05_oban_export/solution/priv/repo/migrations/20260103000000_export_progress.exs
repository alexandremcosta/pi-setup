defmodule Shop.Repo.Migrations.ExportProgress do
  use Ecto.Migration

  def change do
    alter table(:exports) do
      add :stored, :boolean, null: false, default: false
      add :mailed, :boolean, null: false, default: false
    end

    create unique_index(:exports, [:org_id, :key])
  end
end
