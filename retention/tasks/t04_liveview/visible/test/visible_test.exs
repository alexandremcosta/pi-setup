defmodule Shop.VisibleTest do
  use ShopWeb.ConnCase
  alias Shop.Orders

  test "filter comes from the URL and new orders appear" do
    scope = scope()
    p = stocked_product(scope)
    {:ok, a} = Orders.create_order(scope, [{p.id, 1}])
    {:ok, _} = Orders.pay_order(scope, a.id)
    {:ok, view, _} = live(log_in(scope), "/orders?status=pending")
    refute has_element?(view, "#orders-#{a.id}")
    {:ok, b} = Orders.create_order(scope, [{p.id, 1}])
    assert has_element?(view, "#orders-#{b.id}")
  end
end
