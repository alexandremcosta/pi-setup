defmodule Shop.HiddenTest do
  use Shop.DataCase

  test "many sizes and signs" do
    for {cents, text} <- [{0, "0.00"}, {5, "0.05"}, {-5, "-0.05"}, {99_999, "999.99"}, {100_000, "1,000.00"},
                          {-100_000, "-1,000.00"}, {123_456_789, "1,234,567.89"}, {10_000_000, "100,000.00"}] do
      assert Shop.Money.format(cents) == text
    end
  end
end
