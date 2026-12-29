defmodule Shop.HiddenTest do
  use ShopWeb.ConnCase
  alias Shop.{Events, Orders}

  setup do
    scope = scope()
    p = stocked_product(scope, 100)
    %{scope: scope, p: p}
  end

  defp create(scope, p), do: (fn {:ok, o} -> o end).(Orders.create_order(scope, [{p.id, 1}]))
  defp shown(view), do: Regex.scan(~r/id="orders-(\d+)"/, render(view)) |> Enum.map(fn [_, i] -> String.to_integer(i) end)
  defp open(scope, path), do: (fn {:ok, v, _} -> v end).(live(log_in(scope), path))

  test "patching changes the filter without remounting or resubscribing", %{scope: s, p: p} do
    a = create(s, p)
    b = create(s, p)
    {:ok, _} = Orders.pay_order(s, a.id)
    view = open(s, "/orders")
    pid = view.pid
    assert shown(view) == [b.id, a.id]

    for f <- ~w(paid pending all shipped cancelled paid all) do
      view |> element("#filter-#{f}") |> render_click()
    end

    view |> element("#filter-paid") |> render_click()
    assert_patch(view)
    assert view.pid == pid
    assert shown(view) == [a.id]

    subs = Registry.lookup(Shop.PubSub, Events.topic(s.org_id, :orders))
    assert Enum.count(subs, fn {owner, _} -> owner == view.pid end) == 1
  end

  test "invalid status shows all", %{scope: s, p: p} do
    a = create(s, p)
    assert shown(open(s, "/orders?status=bogus")) == [a.id]
    assert shown(open(s, "/orders?status=")) == [a.id]
  end

  test "rows enter at the right position and leave", %{scope: s, p: p} do
    [a, b, c] = for _ <- 1..3, do: create(s, p)
    all = open(s, "/orders")
    paid = open(s, "/orders?status=paid")
    pending = open(s, "/orders?status=pending")
    {:ok, _} = Orders.pay_order(s, c.id)
    {:ok, _} = Orders.pay_order(s, a.id)
    assert shown(paid) == [c.id, a.id]
    {:ok, _} = Orders.pay_order(s, b.id)
    assert shown(paid) == [c.id, b.id, a.id]
    assert shown(pending) == []
    assert shown(all) == [c.id, b.id, a.id]
    assert render(element(all, "#orders-#{b.id}")) =~ "paid"
    refute has_element?(all, "#pay-#{b.id}")
    {:ok, _} = Orders.ship_order(s, b.id)
    assert shown(paid) == [c.id, a.id]
    d = create(s, p)
    assert shown(all) == [d.id, c.id, b.id, a.id]
    assert shown(pending) == [d.id]
    assert shown(paid) == [c.id, a.id]
  end

  test "new orders after a patch respect the new filter", %{scope: s, p: p} do
    view = open(s, "/orders?status=pending")
    view |> element("#filter-paid") |> render_click()
    d = create(s, p)
    assert shown(view) == []
    {:ok, _} = Orders.pay_order(s, d.id)
    assert shown(view) == [d.id]
  end

  test "other organizations never appear", %{scope: s} do
    other = scope(org("Other"))
    op = stocked_product(other)
    view = open(s, "/orders")
    o = create(other, op)
    {:ok, _} = Orders.pay_order(other, o.id)
    assert shown(view) == []
  end

  test "paying works and failure is shown", %{scope: s, p: p} do
    a = create(s, p)
    view = open(s, "/orders")
    view |> element("#pay-#{a.id}") |> render_click()
    assert Repo.get!(Orders.Order, a.id).status == "paid"
    refute has_element?(view, "#flash-error")

    member = scope(Repo.get!(Shop.Accounts.Organization, s.org_id))
    b = create(s, p)
    mview = open(member, "/orders")
    mview |> element("#pay-#{b.id}") |> render_click()
    assert has_element?(mview, "#flash-error")
    assert shown(mview) == [b.id, a.id]
    assert Repo.get!(Orders.Order, b.id).status == "pending"
  end
end
