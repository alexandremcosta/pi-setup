defmodule Shop.Repo.Migrations.Archive do
  use Ecto.Migration

  def change do
    alter table(:products), do: add(:archived_at, :utc_datetime_usec)
  end
end
