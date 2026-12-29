defmodule Shop.Returns do
  import Ecto.Query
  alias Shop.{Audit, Billing, Events, Idempotency, Inventory, Orders, Repo, Scope}
  alias Shop.Returns.{Line, Return}

  def create_return(%Scope{} = scope, order_id, items, key) do
    result =
      Repo.transaction(fn ->
        order = Orders.lock_order!(scope, order_id)
        unless Scope.admin?(scope), do: Repo.rollback(:forbidden)

        case Idempotency.claim!(scope.org_id, "return", key) do
          {:done, id} -> {:old, Repo.get!(Return, id)}
          :new -> {:new, order, record!(scope, order, items, key)}
        end
      end)

    case result do
      {:ok, {:new, order, ret}} ->
        Events.publish(scope.org_id, :orders, {:order_updated, order})
        {:ok, ret}

      {:ok, {:old, ret}} ->
        {:ok, ret}

      error ->
        error
    end
  end

  defp record!(scope, order, items, key) do
    unless order.status == "shipped", do: Repo.rollback(:invalid_state)

    unless items != [] and Enum.all?(items, fn {_, q} -> is_integer(q) and q > 0 end),
      do: Repo.rollback(:invalid_quantity)

    wanted = Enum.reduce(items, %{}, fn {l, q}, acc -> Map.update(acc, l, q, &(&1 + q)) end)
    lines = Map.new(order.line_items, &{&1.id, &1})

    chosen =
      Enum.map(wanted, fn {id, q} ->
        line = lines[id] || Repo.rollback(:invalid_quantity)
        done = Repo.one(from l in Line, where: l.line_item_id == ^id, select: coalesce(sum(l.quantity), 0))
        if done + q > line.quantity, do: Repo.rollback(:invalid_quantity)
        {line, q}
      end)

    refund = Enum.sum(Enum.map(chosen, fn {l, q} -> q * l.unit_price_cents end))
    ret = Repo.insert!(%Return{org_id: scope.org_id, order_id: order.id, refund_cents: refund})

    chosen
    |> Enum.sort_by(fn {l, _} -> l.product_id end)
    |> Enum.each(fn {l, q} ->
      Repo.insert!(%Line{return_id: ret.id, line_item_id: l.id, quantity: q})
      Inventory.return!(scope.org_id, order.id, l.product_id, q)
    end)

    Billing.partial_refund!(order, refund)
    Shop.Workers.NotifyWorker.enqueue!(order, "return:#{ret.id}")
    Audit.log!(scope, "return.created", "return", ret.id)
    Idempotency.complete!(scope.org_id, "return", key, ret.id)
    ret
  end
end
