defmodule Shop.Lots do
  import Ecto.Query
  alias Shop.{Repo, Scope}
  alias Shop.Lots.{Allocation, Lot}
  alias Shop.Orders.Order

  def allocate(%Scope{} = scope, order_id, lines, opts \\ []) do
    today = opts[:today] || Date.utc_today()

    Repo.transaction(fn ->
      lock!(scope, order_id)

      unless lines != [] and Enum.all?(lines, fn {_, q} -> is_integer(q) and q > 0 end),
        do: Repo.rollback(:invalid_quantity)

      case existing(order_id) do
        [] ->
          need = Enum.reduce(lines, %{}, fn {p, q}, acc -> Map.update(acc, p, q, &(&1 + q)) end)
          need |> Enum.sort() |> Enum.flat_map(&take!(scope.org_id, order_id, &1, today))

        found ->
          found
      end
    end)
  end

  def release(%Scope{} = scope, order_id) do
    Repo.transaction(fn ->
      lock!(scope, order_id)

      existing(order_id)
      |> Enum.sort_by(&{&1.product_id, &1.lot_id})
      |> Enum.reduce(0, fn a, total ->
        Repo.update_all(from(l in Lot, where: l.id == ^a.lot_id), inc: [remaining: a.quantity])
        Repo.delete!(a)
        total + a.quantity
      end)
    end)
  end

  defp lock!(scope, order_id) do
    Repo.one(from o in Order, where: o.id == ^order_id and o.org_id == ^scope.org_id, lock: "FOR UPDATE") ||
      Repo.rollback(:not_found)
  end

  defp existing(order_id),
    do: Repo.all(from a in Allocation, where: a.order_id == ^order_id, order_by: [asc: a.id])

  defp take!(org_id, order_id, {product_id, quantity}, today) do
    lots =
      Repo.all(
        from l in Lot,
          where: l.org_id == ^org_id and l.product_id == ^product_id and l.remaining > 0,
          where: is_nil(l.expires_on) or l.expires_on >= ^today,
          order_by: [asc_nulls_last: l.expires_on, asc: l.id],
          lock: "FOR UPDATE"
      )

    {allocs, rest} =
      Enum.reduce(lots, {[], quantity}, fn
        _, {acc, 0} ->
          {acc, 0}

        lot, {acc, rest} ->
          n = min(rest, lot.remaining)
          Repo.update_all(from(l in Lot, where: l.id == ^lot.id), inc: [remaining: -n])

          a = Repo.insert!(%Allocation{org_id: org_id, order_id: order_id, product_id: product_id, lot_id: lot.id, quantity: n})
          {[a | acc], rest - n}
      end)

    if rest > 0, do: Repo.rollback(:out_of_stock)
    Enum.reverse(allocs)
  end
end
