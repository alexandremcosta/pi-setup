defmodule Shop.HiddenTest do
  use Shop.DataCase
  alias Shop.{Audit, Billing, Events, Inventory, Notifications, Orders, Reports, Returns}

  setup do
    s = scope(org(), "admin")
    organization = Repo.get!(Shop.Accounts.Organization, s.org_id)
    buyer = scope(organization)
    p = stocked_product(s, 10, %{price_cents: 500, sku: "A"})
    q = stocked_product(s, 10, %{price_cents: 70, sku: "B"})
    {:ok, o} = Orders.create_order(buyer, [{p.id, 3}, {q.id, 2}])
    {:ok, _} = Orders.pay_order(buyer, o.id)
    {:ok, _} = Orders.ship_order(buyer, o.id)
    lines = Map.new(o.line_items, &{&1.product_id, &1.id})
    %{s: s, buyer: buyer, p: p, q: q, o: o, a: lines[p.id], b: lines[q.id]}
  end

  defp on_hand(s, p), do: Inventory.get_stock(s.org_id, p.id).on_hand
  defp snapshot(s, o) do
    {Inventory.movements(s.org_id, o.id), Billing.Ledger.entries(s.org_id, o.id), Audit.list(s),
     Repo.aggregate(Oban.Job, :count), Billing.payment_for(s.org_id, o.id).status,
     Repo.aggregate(Shop.Returns.Return, :count)}
  end
  defp sales(s), do: Reports.sales_by_product(s) |> Enum.reject(&(&1.units == 0)) |> Enum.map(&{&1.sku, &1.units, &1.revenue_cents})

  test "partial then full", %{s: s, buyer: buyer, p: p, q: q, o: o, a: a, b: b} do
    Events.subscribe(s.org_id, :orders)
    assert {:ok, r1} = Returns.create_return(s, o.id, [{a, 1}, {b, 1}, {a, 1}], "k1")
    assert r1.refund_cents == 1070 and r1.order_id == o.id
    assert_receive {:order_updated, %{id: id}}
    assert id == o.id
    assert {on_hand(s, p), on_hand(s, q)} == {9, 9}
    returned = Inventory.movements(s.org_id, o.id) |> Enum.filter(&(&1.kind == "returned")) |> Enum.map(&{&1.product_id, &1.quantity}) |> Enum.sort()
    assert returned == Enum.sort([{p.id, 2}, {q.id, 1}])
    assert Billing.payment_for(s.org_id, o.id).status == "partially_refunded"
    assert Repo.get!(Orders.Order, o.id).status == "shipped"
    assert sales(s) == [{"A", 1, 500}, {"B", 1, 70}]
    assert [%{subject_type: "return", subject_id: rid}] = Audit.list(s) |> Enum.filter(&(&1.action == "return.created"))
    assert rid == r1.id

    assert {:ok, r2} = Returns.create_return(s, o.id, [{a, 1}, {b, 1}], "k2")
    assert r2.refund_cents == 570
    assert Billing.payment_for(s.org_id, o.id).status == "refunded"
    assert Billing.Ledger.balance(s.org_id, "cash") == 0
    assert Billing.Ledger.balance(s.org_id, "revenue") == 0
    assert sales(s) == []
    Oban.drain_queue(queue: :notifications)
    kinds = Notifications.list(s.org_id, o.id) |> Enum.filter(&String.starts_with?(&1.kind, "return:")) |> Enum.map(&{&1.kind, &1.user_id}) |> Enum.sort()
    assert kinds == Enum.sort([{"return:#{r1.id}", buyer.user_id}, {"return:#{r2.id}", buyer.user_id}])
  end

  test "retry repeats nothing", %{s: s, o: o, a: a} do
    {:ok, r} = Returns.create_return(s, o.id, [{a, 3}], "k")
    before = snapshot(s, o)
    Events.subscribe(s.org_id, :orders)
    assert {:ok, again} = Returns.create_return(s, o.id, [{a, 3}], "k")
    assert again.id == r.id
    assert snapshot(s, o) == before
    refute_receive {:order_updated, _}, 100
  end

  test "rejections leave no trace and free the key", %{s: s, buyer: buyer, p: p, o: o, a: a} do
    other = scope(org("Other"), "admin")
    before = snapshot(s, o)
    assert Returns.create_return(buyer, o.id, [{a, 1}], "k") == {:error, :forbidden}
    assert Returns.create_return(other, o.id, [{a, 1}], "k") == {:error, :not_found}
    {:ok, pending} = Orders.create_order(s, [{p.id, 1}])
    [pl] = pending.line_items
    assert Returns.create_return(s, pending.id, [{pl.id, 1}], "k") == {:error, :invalid_state}
    before = put_elem(before, 2, Audit.list(s))

    for items <- [[], [{a, 0}], [{a, -1}], [{a, 4}], [{a, 2}, {a, 2}], [{pl.id, 1}], [{999_999, 1}], [{a, 1}, {pl.id, 1}]] do
      assert Returns.create_return(s, o.id, items, "k") == {:error, :invalid_quantity}
    end

    assert snapshot(s, o) == before
    assert {:ok, _} = Returns.create_return(s, o.id, [{a, 1}], "k")
  end

  test "concurrency", %{s: s, p: p, o: o, a: a} do
    results =
      1..8
      |> Task.async_stream(fn i -> Returns.create_return(s, o.id, [{a, 1}], "c#{i}") end, max_concurrency: 8)
      |> Enum.map(fn {:ok, r} -> r end)

    assert Enum.count(results, &match?({:ok, _}, &1)) == 3
    assert Enum.count(results, &(&1 == {:error, :invalid_quantity})) == 5
    assert on_hand(s, p) == 10

    ids =
      1..6
      |> Task.async_stream(fn _ -> Returns.create_return(s, o.id, [{Enum.at(o.line_items, 0).id, 1}], "c1") end)
      |> Enum.map(fn {:ok, r} -> r end)

    assert length(Enum.uniq_by(ids, &inspect/1)) == 1
  end
end
