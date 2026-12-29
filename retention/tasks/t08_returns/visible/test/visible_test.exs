defmodule Shop.VisibleTest do
  use Shop.DataCase
  alias Shop.{Billing, Inventory, Orders, Returns}

  test "returning a unit restocks and refunds it" do
    scope = scope(org(), "admin")
    p = stocked_product(scope, 5)
    {:ok, o} = Orders.create_order(scope, [{p.id, 2}])
    {:ok, _} = Orders.pay_order(scope, o.id)
    {:ok, _} = Orders.ship_order(scope, o.id)
    [line] = o.line_items
    assert {:ok, %{refund_cents: 500}} = Returns.create_return(scope, o.id, [{line.id, 1}], "k")
    assert %{on_hand: 4} = Inventory.get_stock(scope.org_id, p.id)
    assert Billing.Ledger.balance(scope.org_id, "cash") == 500
  end
end
