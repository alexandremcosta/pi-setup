defmodule Shop.Coupons do
  import Ecto.Query
  alias Shop.{Audit, Events, Orders, Repo, Scope}
  alias Shop.Coupons.Coupon

  def redeem(%Scope{} = scope, order_id, code) do
    result =
      Repo.transaction(fn ->
        order = Orders.lock_order!(scope, order_id)
        unless Scope.can_manage?(scope, order), do: Repo.rollback(:forbidden)
        unless order.status == "pending", do: Repo.rollback(:invalid_state)

        coupon =
          Repo.one(from c in Coupon, where: c.org_id == ^scope.org_id and fragment("lower(?) = lower(?)", c.code, ^code), lock: "FOR UPDATE") ||
            Repo.rollback(:invalid_coupon)

        cond do
          order.coupon_id == coupon.id -> {:noop, order}
          order.coupon_id -> Repo.rollback(:already_applied)
          true -> {:new, apply!(scope, order, coupon)}
        end
      end)

    case result do
      {:ok, {:new, o}} ->
        Events.publish(o.org_id, :orders, {:order_updated, o})
        {:ok, o}

      {:ok, {:noop, o}} ->
        {:ok, o}

      error ->
        error
    end
  end

  defp apply!(scope, order, coupon) do
    if coupon.expires_on && Date.compare(coupon.expires_on, Date.utc_today()) == :lt, do: Repo.rollback(:expired)
    used = Repo.aggregate(from(o in Orders.Order, where: o.coupon_id == ^coupon.id), :count)
    if used >= coupon.max_uses, do: Repo.rollback(:used_up)
    total = order.total_cents - div(order.total_cents * coupon.percent, 100)
    updated = order |> Ecto.Changeset.change(total_cents: total, coupon_id: coupon.id) |> Repo.update!()
    Audit.log!(scope, "order.discounted", "order", order.id)
    updated
  end
end
