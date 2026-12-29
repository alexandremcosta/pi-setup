defmodule Shop.HiddenTest do
  use ShopWeb.ConnCase
  alias Shop.{Audit, Billing, Events, Inventory, Notifications, Orders}

  setup do
    s = scope()
    organization = Repo.get!(Shop.Accounts.Organization, s.org_id)
    p = stocked_product(s, 10)
    q = stocked_product(s, 10)
    %{s: s, admin: scope(organization, "admin"), peer: scope(organization), p: p, q: q}
  end

  defp create(s, p, q \\ nil) do
    items = if q, do: [{q.id, 1}, {p.id, 2}], else: [{p.id, 2}]
    {:ok, o} = Orders.create_order(s, items)
    o
  end

  defp stock(s, p), do: (fn x -> {x.on_hand, x.reserved} end).(Inventory.get_stock(s.org_id, p.id))
  defp kinds(s, o), do: Inventory.movements(s.org_id, o.id) |> Enum.map(& &1.kind) |> Enum.frequencies()
  defp ledger(s, o), do: Billing.Ledger.entries(s.org_id, o.id) |> Enum.map(&{&1.kind, &1.account, &1.amount_cents}) |> Enum.sort()
  defp drain, do: Oban.drain_queue(queue: :notifications)
  defp notes(s, o), do: Notifications.list(s.org_id, o.id) |> Enum.map(&{&1.kind, &1.user_id}) |> Enum.sort()
  defp actions(s, o), do: Audit.list(s) |> Enum.filter(&(&1.subject_id == o.id and &1.subject_type == "order")) |> Enum.map(& &1.action)

  test "pending order", %{s: s, p: p, q: q} do
    o = create(s, p, q)
    Events.subscribe(s.org_id, :orders)
    assert {:ok, %{status: "cancelled"}} = Orders.cancel_order(s, o.id)
    assert {stock(s, p), stock(s, q)} == {{10, 0}, {10, 0}}
    assert kinds(s, o) == %{"reserved" => 2, "released" => 2}
    assert ledger(s, o) == []
    assert_receive {:order_updated, %{status: "cancelled"}}
    assert actions(s, o) == ["order.created", "order.cancelled"]
    drain()
    assert notes(s, o) == [{"cancelled", s.user_id}]
    before = {Audit.list(s), Repo.aggregate(Oban.Job, :count), kinds(s, o)}
    assert {:ok, %{status: "cancelled"}} = Orders.cancel_order(s, o.id)
    refute_receive {:order_updated, _}, 100
    assert {Audit.list(s), Repo.aggregate(Oban.Job, :count), kinds(s, o)} == before
    assert Orders.pay_order(s, o.id) == {:error, :invalid_state}
  end

  test "paid order, admin cancels for owner, undelivered paid notice", %{s: s, admin: admin, p: p} do
    o = create(s, p)
    {:ok, _} = Orders.pay_order(s, o.id)
    assert {:ok, _} = Orders.cancel_order(admin, o.id)
    assert Billing.payment_for(s.org_id, o.id).status == "refunded"
    assert ledger(s, o) == Enum.sort([{"capture", "cash", 1000}, {"capture", "revenue", -1000}, {"refund", "cash", -1000}, {"refund", "revenue", 1000}])
    drain()
    assert notes(s, o) == [{"cancelled", s.user_id}]
  end

  test "access and state", %{s: s, peer: peer, p: p} do
    o = create(s, p)
    other = scope(org("Other"), "admin")
    assert Orders.cancel_order(other, o.id) == {:error, :not_found}
    assert Orders.cancel_order(s, 999_999) == {:error, :not_found}
    assert Orders.cancel_order(peer, o.id) == {:error, :forbidden}
    assert stock(s, p) == {10, 2}
    {:ok, _} = Orders.pay_order(s, o.id)
    {:ok, _} = Orders.ship_order(s, o.id)
    assert Orders.cancel_order(s, o.id) == {:error, :invalid_state}
    assert Billing.payment_for(s.org_id, o.id).status == "captured"
    c = create(s, p)
    {:ok, _} = Orders.cancel_order(s, c.id)
    assert Orders.cancel_order(peer, c.id) == {:error, :forbidden}
    assert Orders.cancel_order(other, c.id) == {:error, :not_found}
  end

  test "cancel races", %{s: s, p: p} do
    for i <- 1..12 do
      o = create(s, p)
      if rem(i, 2) == 0, do: {:ok, _} = Orders.pay_order(s, o.id)
      other = if rem(i, 2) == 0, do: &Orders.ship_order/2, else: &Orders.pay_order/2

      [Task.async(fn -> Orders.cancel_order(s, o.id) end), Task.async(fn -> other.(s, o.id) end),
       Task.async(fn -> Orders.cancel_order(s, o.id) end)]
      |> Task.await_many(15_000)

      status = Repo.get!(Orders.Order, o.id).status
      k = kinds(s, o)
      assert status in ["cancelled", "shipped"]
      assert Map.get(k, "released", 0) == if(status == "cancelled", do: 1, else: 0)
      assert Map.get(k, "shipped", 0) == if(status == "shipped", do: 1, else: 0)
      cash = ledger(s, o) |> Enum.filter(&(elem(&1, 1) == "cash")) |> Enum.map(&elem(&1, 2)) |> Enum.sum()
      assert cash == if(status == "shipped", do: 1000, else: 0)
      assert Enum.count(actions(s, o), &(&1 == "order.cancelled")) == if(status == "cancelled", do: 1, else: 0)

      if status == "shipped" do
        {:ok, _} = Repo.query("update stock_items set on_hand = on_hand + 2 where product_id = $1", [p.id])
      end

      assert stock(s, p) == {10, 0}
    end
  end

  test "button visibility and behaviour", %{s: s, peer: peer, p: p} do
    a = create(s, p)
    b = create(s, p)
    {:ok, _} = Orders.pay_order(s, b.id)
    {:ok, _} = Orders.ship_order(s, b.id)
    {:ok, pv, _} = live(log_in(peer), "/orders")
    refute has_element?(pv, "#cancel-#{a.id}")
    {:ok, view, _} = live(log_in(s), "/orders")
    refute has_element?(view, "#cancel-#{b.id}")
    view |> element("#cancel-#{a.id}") |> render_click()
    assert Repo.get!(Orders.Order, a.id).status == "cancelled"
    refute has_element?(view, "#cancel-#{a.id}")
    assert render(element(view, "#orders-#{a.id}")) =~ "cancelled"
  end

  test "stale page shows a failure", %{s: s, p: p} do
    a = create(s, p)
    {:ok, view, _} = live(log_in(s), "/orders")
    Repo.query!("update orders set status = 'shipped' where id = $1", [a.id])
    view |> element("#cancel-#{a.id}") |> render_click()
    assert has_element?(view, "#flash-error")
  end
end
