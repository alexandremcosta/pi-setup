defmodule Shop.VisibleTest do
  use Shop.DataCase
  alias Shop.Orders

  test "orders sharing a timestamp are neither lost nor repeated" do
    scope = scope()
    at = ~U[2026-03-01 10:00:00.000000Z]

    ids =
      for _ <- 1..5 do
        Repo.insert!(%Orders.Order{org_id: scope.org_id, user_id: scope.user_id, inserted_at: at}).id
      end

    {:ok, a} = Orders.page_orders(scope, limit: 2)
    {:ok, b} = Orders.page_orders(scope, limit: 2, after: a.next_cursor)
    {:ok, c} = Orders.page_orders(scope, limit: 2, after: b.next_cursor)
    assert Enum.map(a.entries ++ b.entries ++ c.entries, & &1.id) == Enum.reverse(ids)
    assert c.next_cursor == nil
  end
end
