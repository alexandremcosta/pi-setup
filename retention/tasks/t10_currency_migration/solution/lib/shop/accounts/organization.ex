defmodule Shop.Accounts.Organization do
  use Ecto.Schema

  schema "organizations" do
    field :name, :string
    field :currency, :string, default: "USD"
    timestamps(type: :utc_datetime_usec)
  end
end
