defmodule Shop.Orders do
  import Ecto.Query
  alias Shop.{Audit, Billing, Events, Inventory, Repo, Scope}
  alias Shop.Orders.{LineItem, Order, State}
  alias Shop.Workers.NotifyWorker

  def fetch_order(%Scope{org_id: org_id}, id) do
    case Repo.get_by(Order, id: id, org_id: org_id) do
      nil -> {:error, :not_found}
      order -> {:ok, Repo.preload(order, :line_items)}
    end
  end

  def list_orders(%Scope{org_id: org_id}, filters \\ %{}) do
    query = from o in Order, where: o.org_id == ^org_id, order_by: [desc: o.inserted_at, desc: o.id]

    query =
      case filters[:status] do
        nil -> query
        status -> where(query, [o], o.status == ^status)
      end

    Repo.all(query)
  end

  def create_order(%Scope{} = scope, items) do
    result =
      Repo.transaction(fn ->
        lines = Enum.map(items, &price_line!(scope, &1))
        total = Shop.Money.sum(Enum.map(lines, &(&1.quantity * &1.unit_price_cents)))
        order = Repo.insert!(%Order{org_id: scope.org_id, user_id: scope.user_id, total_cents: total})
        Enum.each(lines, &Repo.insert!(%{&1 | order_id: order.id}))
        Inventory.reserve!(scope.org_id, order.id, lines)
        Audit.log!(scope, "order.created", "order", order.id)
        Repo.preload(order, :line_items)
      end)

    publish(result, :order_created)
  end

  defp price_line!(scope, {product_id, quantity}) when quantity > 0 do
    case Shop.Catalog.fetch_product(scope, product_id) do
      {:ok, product} -> %LineItem{product_id: product.id, quantity: quantity, unit_price_cents: product.price_cents}
      {:error, reason} -> Repo.rollback(reason)
    end
  end

  def pay_order(%Scope{} = scope, id) do
    transition(scope, id, "paid", "order.paid", fn order ->
      Billing.capture!(order)
      NotifyWorker.enqueue!(order, "paid")
    end)
  end

  def ship_order(%Scope{} = scope, id) do
    transition(scope, id, "shipped", "order.shipped", fn order ->
      Inventory.ship!(order.org_id, order.id, order.line_items)
      NotifyWorker.enqueue!(order, "shipped")
    end)
  end

  def cancel_order(%Scope{} = scope, id) do
    result =
      Repo.transaction(fn ->
        order = lock_order!(scope, id)
        unless Scope.can_manage?(scope, order), do: Repo.rollback(:forbidden)

        if order.status == "cancelled" do
          {:noop, order}
        else
          unless State.allowed?(order.status, "cancelled"), do: Repo.rollback(:invalid_state)
          Inventory.release!(order.org_id, order.id, order.line_items)
          if order.status == "paid", do: Billing.refund!(order)
          NotifyWorker.enqueue!(order, "cancelled")
          updated = order |> Ecto.Changeset.change(status: "cancelled") |> Repo.update!()
          Audit.log!(scope, "order.cancelled", "order", order.id)
          {:changed, updated}
        end
      end)

    case result do
      {:ok, {:changed, order}} -> publish({:ok, order}, :order_updated)
      {:ok, {:noop, order}} -> {:ok, order}
      error -> error
    end
  end

  defp transition(scope, id, to, action, effect) do
    result =
      Repo.transaction(fn ->
        order = lock_order!(scope, id)
        unless Scope.can_manage?(scope, order), do: Repo.rollback(:forbidden)
        unless State.allowed?(order.status, to), do: Repo.rollback(:invalid_state)
        effect.(order)
        updated = order |> Ecto.Changeset.change(status: to) |> Repo.update!()
        Audit.log!(scope, action, "order", order.id)
        updated
      end)

    publish(result, :order_updated)
  end

  def lock_order!(%Scope{org_id: org_id}, id) do
    query = from o in Order, where: o.id == ^id and o.org_id == ^org_id, lock: "FOR UPDATE"

    case Repo.one(query) do
      nil -> Repo.rollback(:not_found)
      order -> Repo.preload(order, :line_items)
    end
  end

  defp publish({:ok, order} = result, event) do
    Events.publish(order.org_id, :orders, {event, order})
    result
  end

  defp publish(error, _event), do: error
end
