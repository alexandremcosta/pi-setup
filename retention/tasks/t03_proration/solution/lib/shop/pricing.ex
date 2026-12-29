defmodule Shop.Pricing do
  def invoice(lines, discount, tax_bp) do
    gross = Enum.map(lines, &(&1.quantity * &1.unit_price_cents))
    total = Enum.sum(gross)

    if discount < 0 or discount > total do
      {:error, :invalid_discount}
    else
      ids = Enum.map(lines, & &1.id)
      discounts = split(discount, gross, ids)
      nets = Enum.zip_with(gross, discounts, &-/2)
      tax = div(Enum.sum(nets) * tax_bp + 5_000, 10_000)
      taxes = split(tax, nets, ids)

      rows =
        [lines, gross, discounts, nets, taxes]
        |> Enum.zip_with(fn [l, g, d, n, t] ->
          %{id: l.id, quantity: l.quantity, gross: g, discount: d, net: n, tax: t, total: n + t}
        end)

      {:ok, rows}
    end
  end

  def refund(row, already, quantity) do
    if quantity >= 1 and already >= 0 and already + quantity <= row.quantity do
      {:ok, div(row.total * (already + quantity), row.quantity) - div(row.total * already, row.quantity)}
    else
      {:error, :invalid_quantity}
    end
  end

  defp split(amount, basis, ids) do
    sum = Enum.sum(basis)

    if sum == 0 do
      Enum.map(basis, fn _ -> 0 end)
    else
      floors = Enum.map(basis, &div(amount * &1, sum))
      left = amount - Enum.sum(floors)

      winners =
        [basis, ids]
        |> Enum.zip_with(fn [b, id] -> {-rem(amount * b, sum), id} end)
        |> Enum.sort()
        |> Enum.take(left)
        |> MapSet.new(&elem(&1, 1))

      Enum.zip_with(floors, ids, fn f, id -> if id in winners, do: f + 1, else: f end)
    end
  end
end
