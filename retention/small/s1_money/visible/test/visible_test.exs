defmodule Shop.VisibleTest do
  use Shop.DataCase

  test "groups thousands" do
    assert Shop.Money.format(123_456) == "1,234.56"
  end
end
