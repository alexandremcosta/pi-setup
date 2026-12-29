defmodule Shop.VisibleTest do
  use Shop.DataCase
  alias Shop.{Lots, Orders}

  test "picks the earliest expiry across several lots" do
    scope = scope()
    p = stocked_product(scope)
    {:ok, order} = Orders.create_order(scope, [{p.id, 1}])
    lot = fn exp, n -> Repo.insert!(%Lots.Lot{org_id: scope.org_id, product_id: p.id, code: "c", expires_on: exp, remaining: n}) end
    late = lot.(~D[2027-05-01], 5)
    soon = lot.(~D[2027-02-01], 2)

    assert {:ok, [a, b]} = Lots.allocate(scope, order.id, [{p.id, 3}], today: ~D[2027-01-01])
    assert {a.lot_id, a.quantity, b.lot_id, b.quantity} == {soon.id, 2, late.id, 1}
  end
end
