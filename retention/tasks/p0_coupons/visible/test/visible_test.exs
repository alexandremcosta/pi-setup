defmodule Shop.VisibleTest do
  use Shop.DataCase
  alias Shop.{Coupons, Orders}

  test "applies the discount once" do
    scope = scope()
    p = stocked_product(scope, 5, %{price_cents: 999})
    {:ok, o} = Orders.create_order(scope, [{p.id, 1}])
    Repo.insert!(%Coupons.Coupon{org_id: scope.org_id, code: "Ten", percent: 10, max_uses: 2})
    assert {:ok, %{total_cents: 900}} = Coupons.redeem(scope, o.id, "TEN")
    assert {:ok, %{total_cents: 900}} = Coupons.redeem(scope, o.id, "ten")
  end
end
