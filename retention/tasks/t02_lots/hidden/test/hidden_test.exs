defmodule Shop.HiddenTest do
  use Shop.DataCase
  alias Shop.{Lots, Orders}

  @today ~D[2027-01-01]

  setup do
    scope = scope()
    p = stocked_product(scope, 1000)
    q = stocked_product(scope, 1000)
    %{scope: scope, p: p, q: q}
  end

  defp order(scope, p), do: (fn {:ok, o} -> o end).(Orders.create_order(scope, [{p.id, 1}]))

  defp lot(scope, p, exp, n),
    do: Repo.insert!(%Lots.Lot{org_id: scope.org_id, product_id: p.id, code: "c", expires_on: exp, remaining: n})

  defp left(lot), do: Repo.get!(Lots.Lot, lot.id).remaining
  defp shape(list), do: Enum.map(list, &{&1.product_id, &1.lot_id, &1.quantity})
  defp alloc(scope, o, lines), do: Lots.allocate(scope, o.id, lines, today: @today)

  test "ordering, expiry boundary, nil last, ties, duplicate lines", %{scope: s, p: p, q: q} do
    none = lot(s, p, nil, 5)
    expired = lot(s, p, ~D[2026-12-31], 50)
    b = lot(s, p, ~D[2027-03-01], 2)
    today = lot(s, p, @today, 1)
    c = lot(s, p, ~D[2027-03-01], 2)
    other = lot(s, q, nil, 3)
    {:ok, got} = alloc(s, order(s, p), [{q.id, 1}, {p.id, 4}, {p.id, 3}])

    assert shape(got) == [
             {p.id, today.id, 1}, {p.id, b.id, 2}, {p.id, c.id, 2}, {p.id, none.id, 2},
             {q.id, other.id, 1}
           ]

    assert Enum.map([none, expired, b, today, c, other], &left/1) == [3, 50, 0, 0, 0, 2]
  end

  test "all or nothing", %{scope: s, p: p, q: q} do
    a = lot(s, p, nil, 5)
    lot(s, q, nil, 1)
    o = order(s, p)
    assert alloc(s, o, [{p.id, 2}, {q.id, 2}]) == {:error, :out_of_stock}
    assert left(a) == 5
    assert Repo.aggregate(Lots.Allocation, :count) == 0
    assert {:ok, [_]} = alloc(s, o, [{p.id, 5}])
  end

  test "validation and tenancy", %{scope: s, p: p} do
    a = lot(s, p, nil, 5)
    o = order(s, p)

    for lines <- [[], [{p.id, 0}], [{p.id, -1}], [{p.id, 1.5}], [{p.id, 3}, {p.id, -1}]] do
      assert alloc(s, o, lines) == {:error, :invalid_quantity}
    end

    other = scope(org("Other"))
    assert alloc(other, o, [{p.id, 1}]) == {:error, :not_found}
    assert Lots.release(other, o.id) == {:error, :not_found}
    assert Lots.release(s, 999_999) == {:error, :not_found}
    op = stocked_product(other, 5)
    oo = order(other, op)
    assert alloc(other, oo, [{p.id, 1}]) == {:error, :out_of_stock}
    assert left(a) == 5
  end

  test "repeat and release", %{scope: s, p: p} do
    a = lot(s, p, ~D[2027-02-01], 2)
    b = lot(s, p, nil, 5)
    o = order(s, p)
    {:ok, first} = alloc(s, o, [{p.id, 3}])
    {:ok, again} = alloc(s, o, [{p.id, 1}])
    assert shape(again) == shape(first)
    assert {left(a), left(b)} == {0, 4}
    assert Lots.release(s, o.id) == {:ok, 3}
    assert Lots.release(s, o.id) == {:ok, 0}
    assert {left(a), left(b)} == {2, 5}
    assert {:ok, _} = alloc(s, o, [{p.id, 1}])
    assert left(a) == 1
  end

  test "concurrent orders never oversell or deadlock", %{scope: s, p: p, q: q} do
    lots = [lot(s, p, ~D[2027-02-01], 7), lot(s, p, nil, 6), lot(s, q, nil, 13)]
    orders = for _ <- 1..16, do: order(s, p)

    results =
      orders
      |> Enum.with_index()
      |> Task.async_stream(
        fn {o, i} ->
          lines = if rem(i, 2) == 0, do: [{p.id, 1}, {q.id, 1}], else: [{q.id, 1}, {p.id, 1}]
          alloc(s, o, lines)
        end,
        max_concurrency: 16, timeout: 15_000)
      |> Enum.map(fn {:ok, r} -> r end)

    assert Enum.count(results, &match?({:ok, _}, &1)) == 13
    assert Enum.count(results, &(&1 == {:error, :out_of_stock})) == 3
    assert Enum.map(lots, &left/1) == [0, 0, 0]
  end

  test "concurrent calls for one order allocate once", %{scope: s, p: p} do
    for _ <- 1..5 do
      a = lot(s, p, nil, 50)
      o = order(s, p)

      results =
        1..8
        |> Task.async_stream(fn _ -> alloc(s, o, [{p.id, 2}]) end, max_concurrency: 8)
        |> Enum.map(fn {:ok, {:ok, list}} -> shape(list) end)

      assert length(Enum.uniq(results)) == 1
      assert Repo.aggregate(from(x in Lots.Allocation, where: x.order_id == ^o.id), :sum, :quantity) == 2
      Repo.delete_all(from x in Lots.Allocation, where: x.order_id == ^o.id)
      Repo.delete!(Repo.get!(Lots.Lot, a.id))
    end
  end
end
