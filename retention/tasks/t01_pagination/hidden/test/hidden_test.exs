defmodule Shop.HiddenTest do
  use Shop.DataCase
  alias Shop.Orders

  defp insert(scope, sec, us \\ 0, status \\ "pending") do
    at = DateTime.add(~U[2026-03-01 10:00:00.000000Z], sec * 1_000_000 + us, :microsecond)
    Repo.insert!(%Orders.Order{org_id: scope.org_id, user_id: scope.user_id, inserted_at: at, status: status})
  end

  defp ids(page), do: Enum.map(page.entries, & &1.id)
  defp page(scope, opts), do: (fn {:ok, p} -> p end).(Orders.page_orders(scope, opts))

  defp walk(scope, opts, cursor \\ nil, acc \\ []) do
    p = page(scope, if(cursor, do: [after: cursor] ++ opts, else: opts))
    acc = acc ++ [p]
    if p.next_cursor, do: walk(scope, opts, p.next_cursor, acc), else: acc
  end

  setup do
    scope = scope()
    other = scope(org("Other"))
    for i <- 1..3, do: insert(other, i)
    orders = for {s, u} <- [{0, 0}, {0, 0}, {0, 1}, {1, 0}, {1, 0}, {1, 0}, {2, 5}], do: insert(scope, s, u)
    expected = orders |> Enum.sort_by(&{DateTime.to_unix(&1.inserted_at, :microsecond), &1.id}, :desc) |> Enum.map(& &1.id)
    %{scope: scope, other: other, expected: expected}
  end

  test "forward and backward walks agree for every page size", %{scope: scope, expected: expected} do
    for limit <- 1..8 do
      pages = walk(scope, limit: limit)
      assert Enum.flat_map(pages, &ids/1) == expected
      assert hd(pages).prev_cursor == nil
      assert List.last(pages).next_cursor == nil

      for {prev, cur} <- Enum.zip(pages, tl(pages)) do
        back = page(scope, limit: limit, before: cur.prev_cursor)
        assert ids(back) == ids(prev)
        assert back.next_cursor != nil
      end
    end
  end

  test "exact multiple has no dangling cursor", %{scope: scope} do
    p = page(scope, limit: 7)
    assert p.next_cursor == nil and p.prev_cursor == nil
  end

  test "status filter applies to entries and cursors", %{scope: scope} do
    a = insert(scope, 10, 0, "paid")
    b = insert(scope, 9, 0, "paid")
    first = page(scope, status: "paid", limit: 1)
    assert ids(first) == [a.id] and first.prev_cursor == nil
    second = page(scope, status: "paid", limit: 1, after: first.next_cursor)
    assert ids(second) == [b.id] and second.next_cursor == nil and second.prev_cursor != nil
    assert page(scope, status: "shipped") == %{entries: [], next_cursor: nil, prev_cursor: nil}
  end

  test "inserts between requests", %{scope: scope, expected: expected} do
    a = page(scope, limit: 3)
    newer = insert(scope, 100)
    b = page(scope, limit: 3, after: a.next_cursor)
    assert ids(b) == Enum.slice(expected, 3, 3)
    back = page(scope, limit: 3, before: b.prev_cursor)
    assert ids(back) == Enum.take(expected, 3)
    assert back.prev_cursor != nil
    assert ids(page(scope, limit: 3, before: back.prev_cursor)) == [newer.id]
  end

  test "limit is clamped and nil options are absent", %{scope: scope} do
    assert length(page(scope, limit: 0).entries) == 1
    assert length(page(scope, limit: -5).entries) == 1
    for i <- 1..100, do: insert(scope, 1000 + i)
    assert length(page(scope, limit: 1000).entries) == 100
    assert length(page(scope, []).entries) == 20
    assert length(page(scope, status: nil, after: nil, before: nil).entries) == 20
  end

  test "bad cursors", %{scope: scope} do
    good = page(scope, limit: 2).next_cursor

    for bad <- ["", "x", "????", String.slice(good, 0, div(String.length(good), 2)), "garbage" <> good,
                Base.encode64("a|b"), Base.url_encode64(<<0, 255, 3>>)],
        key <- [:after, :before] do
      assert Orders.page_orders(scope, [{key, bad}]) == {:error, :invalid_cursor}
    end
  end

  test "a cursor from another organization stays scoped", %{scope: scope, other: other, expected: expected} do
    cursor = page(other, limit: 1).next_cursor
    {:ok, p} = Orders.page_orders(scope, after: cursor)
    assert Enum.all?(ids(p), &(&1 in expected))
  end
end
