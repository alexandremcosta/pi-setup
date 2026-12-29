defmodule Shop.HiddenTest do
  use Shop.DataCase

  alias Shop.Orders.State

  test "next and terminal" do
    assert State.next("pending") == ["paid", "cancelled"]
    assert State.next("shipped") == []
    assert State.next("nope") == []
    assert State.terminal?("shipped")
    assert State.terminal?("cancelled")
    refute State.terminal?("pending")
    refute State.terminal?("paid")
    refute State.terminal?("nope")
  end
end
