defmodule Shop.Pricing do
  def invoice(lines, discount_cents, tax_bp) do
    gross_total = Enum.sum(Enum.map(lines, &(&1.quantity * &1.unit_price_cents)))

    rows =
      Enum.map(lines, fn line ->
        gross = line.quantity * line.unit_price_cents
        discount = round(discount_cents * gross / gross_total)
        net = gross - discount
        tax = round(net * tax_bp / 10_000)
        %{id: line.id, quantity: line.quantity, gross: gross, discount: discount, net: net, tax: tax, total: net + tax}
      end)

    {:ok, rows}
  end

  def refund(row, _already, quantity), do: {:ok, round(row.total / row.quantity) * quantity}
end
