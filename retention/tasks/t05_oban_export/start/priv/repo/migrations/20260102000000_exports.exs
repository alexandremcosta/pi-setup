defmodule Shop.Repo.Migrations.Exports do
  use Ecto.Migration

  def change do
    create table(:exports) do
      add :org_id, references(:organizations), null: false
      add :user_id, references(:users), null: false
      add :key, :string, null: false
      add :status, :string, null: false, default: "queued"
      timestamps(type: :utc_datetime_usec)
    end

    create table(:storage_objects) do
      add :key, :string, null: false
      add :body, :text, null: false
    end

    create unique_index(:storage_objects, [:key])

    create table(:sent_emails) do
      add :org_id, :bigint, null: false
      add :user_id, :bigint, null: false
      add :subject, :string, null: false
    end
  end
end
