defmodule Shop.Catalog.Product do
  use Ecto.Schema
  import Ecto.Changeset

  schema "products" do
    field :org_id, :integer
    field :sku, :string
    field :name, :string
    field :price_cents, :integer
    timestamps(type: :utc_datetime_usec)
  end

  def changeset(product, attrs) do
    product
    |> cast(attrs, [:sku, :name, :price_cents])
    |> update_change(:sku, &(&1 && &1 |> String.trim() |> String.upcase()))
    |> update_change(:name, &(&1 && String.trim(&1)))
    |> validate_required([:sku, :name, :price_cents])
    |> validate_length(:name, max: 120)
    |> validate_number(:price_cents, greater_than_or_equal_to: 0)
    |> unique_constraint([:org_id, :sku])
  end
end
