defmodule Shop.Repo.Migrations.Currency do
  use Ecto.Migration

  def up do
    alter table(:organizations), do: add(:currency, :string, null: false, default: "USD")

    alter table(:orders) do
      add :total_minor, :bigint
      add :currency, :string
    end

    execute """
    create function orders_sync_total() returns trigger language plpgsql as $$
    begin
      if TG_OP = 'INSERT' or NEW.total_cents is distinct from OLD.total_cents then
        NEW.total_minor := NEW.total_cents;
        if NEW.currency is null then
          select currency into NEW.currency from organizations where id = NEW.org_id;
        end if;
      end if;
      return NEW;
    end $$
    """

    execute "create trigger orders_sync_total before insert or update on orders for each row execute function orders_sync_total()"
  end

  def down, do: raise("irreversible")
end
