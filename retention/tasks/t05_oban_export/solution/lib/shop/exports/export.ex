defmodule Shop.Exports.Export do
  use Ecto.Schema

  schema "exports" do
    field :org_id, :integer
    field :user_id, :integer
    field :key, :string
    field :status, :string, default: "queued"
    field :stored, :boolean, default: false
    field :mailed, :boolean, default: false
    timestamps(type: :utc_datetime_usec)
  end
end
