defmodule Shop.Repo.Migrations.Coupons do
  use Ecto.Migration

  def change do
    create table(:coupons) do
      add :org_id, references(:organizations), null: false
      add :code, :string, null: false
      add :percent, :integer, null: false
      add :max_uses, :integer, null: false
      add :expires_on, :date
    end

    alter table(:orders), do: add(:coupon_id, references(:coupons))
  end
end
