defmodule Shop.RegressionTest do
  use Shop.DataCase
  alias Shop.{Billing, Inventory, Orders}

  test "create, pay and ship an order" do
    scope = scope()
    product = stocked_product(scope, 5)
    {:ok, order} = Orders.create_order(scope, [{product.id, 2}])
    assert order.total_cents == 1000
    assert {:ok, %{status: "paid"}} = Orders.pay_order(scope, order.id)
    assert Billing.Ledger.balance(scope.org_id, "cash") == 1000
    assert {:ok, %{status: "shipped"}} = Orders.ship_order(scope, order.id)
    assert %{on_hand: 3, reserved: 0} = Inventory.get_stock(scope.org_id, product.id)
  end

  test "rejects insufficient stock without side effects" do
    scope = scope()
    product = stocked_product(scope, 1)
    assert {:error, :out_of_stock} = Orders.create_order(scope, [{product.id, 2}])
    assert Repo.aggregate(Shop.Orders.Order, :count) == 0
  end

  test "another organization cannot see an order" do
    scope = scope()
    product = stocked_product(scope)
    {:ok, order} = Orders.create_order(scope, [{product.id, 1}])
    assert {:error, :not_found} = Orders.fetch_order(scope(org("Other")), order.id)
  end
end
