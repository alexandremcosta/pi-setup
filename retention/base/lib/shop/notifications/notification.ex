defmodule Shop.Notifications.Notification do
  use Ecto.Schema

  schema "notifications" do
    field :org_id, :integer
    field :user_id, :integer
    field :order_id, :integer
    field :kind, :string
    timestamps(type: :utc_datetime_usec, updated_at: false)
  end
end
