defmodule Shop.Lots.Lot do
  use Ecto.Schema

  schema "lots" do
    field :org_id, :integer
    field :product_id, :integer
    field :code, :string
    field :expires_on, :date
    field :remaining, :integer
  end
end
