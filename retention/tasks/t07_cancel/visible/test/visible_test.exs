defmodule Shop.VisibleTest do
  use Shop.DataCase
  alias Shop.{Billing, Inventory, Orders}

  test "cancelling a paid order returns stock and money" do
    scope = scope()
    p = stocked_product(scope, 5)
    {:ok, o} = Orders.create_order(scope, [{p.id, 2}])
    {:ok, _} = Orders.pay_order(scope, o.id)
    assert {:ok, %{status: "cancelled"}} = Orders.cancel_order(scope, o.id)
    assert %{on_hand: 5, reserved: 0} = Inventory.get_stock(scope.org_id, p.id)
    assert Billing.Ledger.balance(scope.org_id, "cash") == 0
  end
end
