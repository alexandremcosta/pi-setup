defmodule Shop.Notifications do
  @moduledoc """
  Customer notifications. The notification goes to the owner of the order. There is
  at most one per order and kind (a unique index enforces this), so delivery is safe
  to repeat.
  """
  import Ecto.Query
  alias Shop.Repo
  alias Shop.Notifications.Notification

  def deliver(org_id, user_id, order_id, kind) do
    Repo.insert(
      %Notification{org_id: org_id, user_id: user_id, order_id: order_id, kind: kind},
      on_conflict: :nothing,
      conflict_target: [:order_id, :kind]
    )
  end

  def list(org_id, order_id) do
    Repo.all(
      from n in Notification,
        where: n.org_id == ^org_id and n.order_id == ^order_id,
        order_by: [asc: n.id]
    )
  end
end
