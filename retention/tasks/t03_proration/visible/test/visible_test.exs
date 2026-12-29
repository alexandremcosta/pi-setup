defmodule Shop.VisibleTest do
  use ExUnit.Case
  alias Shop.Pricing

  test "discount cents add up and ties go to the lower id" do
    lines = for id <- [3, 1, 2], do: %{id: id, quantity: 1, unit_price_cents: 100}
    {:ok, rows} = Pricing.invoice(lines, 100, 0)
    assert Enum.map(rows, &{&1.id, &1.discount}) == [{3, 33}, {1, 34}, {2, 33}]
  end

  test "refunding unit by unit returns exactly the line total" do
    row = %{quantity: 3, total: 100}
    assert Enum.map(0..2, &Pricing.refund(row, &1, 1)) == [ok: 33, ok: 33, ok: 34]
  end
end
