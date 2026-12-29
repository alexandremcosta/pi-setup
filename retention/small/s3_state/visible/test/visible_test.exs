defmodule Shop.VisibleTest do
  use Shop.DataCase

  test "next statuses" do
    assert Shop.Orders.State.next("paid") == ["shipped", "cancelled"]
  end
end
