defmodule Shop.HiddenTest do
  use Shop.DataCase
  alias Shop.{Coupons, Events, Orders}

  setup do
    s = scope()
    p = stocked_product(s, 100, %{price_cents: 999})
    c = Repo.insert!(%Coupons.Coupon{org_id: s.org_id, code: "Ten", percent: 10, max_uses: 3})
    %{s: s, p: p, c: c}
  end

  defp order(s, p), do: (fn {:ok, o} -> o end).(Orders.create_order(s, [{p.id, 1}]))

  test "errors", %{s: s, p: p, c: c} do
    o = order(s, p)
    assert Coupons.redeem(s, o.id, "nope") == {:error, :invalid_coupon}
    assert Coupons.redeem(s, o.id, "T%") == {:error, :invalid_coupon}
    assert Coupons.redeem(scope(org("O")), o.id, "ten") == {:error, :not_found}
    peer = scope(Repo.get!(Shop.Accounts.Organization, s.org_id))
    assert Coupons.redeem(peer, o.id, "ten") == {:error, :forbidden}
    Repo.insert!(%Coupons.Coupon{org_id: s.org_id, code: "old", percent: 5, max_uses: 9, expires_on: Date.add(Date.utc_today(), -1)})
    assert Coupons.redeem(s, o.id, "old") == {:error, :expired}
    Events.subscribe(s.org_id, :orders)
    assert {:ok, _} = Coupons.redeem(s, o.id, "ten")
    assert_receive {:order_updated, _}
    assert {:ok, _} = Coupons.redeem(s, o.id, "ten")
    refute_receive {:order_updated, _}, 50
    Repo.insert!(%Coupons.Coupon{org_id: s.org_id, code: "two", percent: 5, max_uses: 9})
    assert Coupons.redeem(s, o.id, "two") == {:error, :already_applied}
    assert Enum.count(Shop.Audit.list(s), &(&1.action == "order.discounted")) == 1
    assert c.id
  end

  test "max uses under concurrency", %{s: s, p: p} do
    orders = for _ <- 1..10, do: order(s, p)
    ok = orders |> Task.async_stream(&Coupons.redeem(s, &1.id, "ten"), max_concurrency: 10) |> Enum.count(&match?({:ok, {:ok, _}}, &1))
    assert ok == 3
  end
end
