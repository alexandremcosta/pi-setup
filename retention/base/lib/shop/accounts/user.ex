defmodule Shop.Accounts.User do
  use Ecto.Schema

  schema "users" do
    field :org_id, :integer
    field :email, :string
    field :role, :string, default: "member"
    timestamps(type: :utc_datetime_usec)
  end
end
