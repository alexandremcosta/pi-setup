defmodule Shop.Audit.Entry do
  use Ecto.Schema

  schema "audit_entries" do
    field :org_id, :integer
    field :user_id, :integer
    field :action, :string
    field :subject_type, :string
    field :subject_id, :integer
    timestamps(type: :utc_datetime_usec, updated_at: false)
  end
end
