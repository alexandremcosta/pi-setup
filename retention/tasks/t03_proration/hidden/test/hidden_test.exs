defmodule Shop.HiddenTest do
  use ExUnit.Case
  alias Shop.Pricing

  defp split(amount, basis) do
    sum = Enum.sum(Enum.map(basis, &elem(&1, 1)))

    if sum == 0 do
      Map.new(basis, fn {id, _} -> {id, 0} end)
    else
      floors = Map.new(basis, fn {id, b} -> {id, div(amount * b, sum)} end)
      left = amount - Enum.sum(Map.values(floors))

      basis
      |> Enum.sort_by(fn {id, b} -> {-rem(amount * b, sum), id} end)
      |> Enum.take(left)
      |> Enum.reduce(floors, fn {id, _}, acc -> Map.update!(acc, id, &(&1 + 1)) end)
    end
  end

  defp check(lines, discount, bp) do
    {:ok, rows} = Pricing.invoice(lines, discount, bp)
    assert Enum.map(rows, & &1.id) == Enum.map(lines, & &1.id)
    gross = Enum.map(lines, &{&1.id, &1.quantity * &1.unit_price_cents})
    d = split(discount, gross)
    nets = Enum.map(gross, fn {id, g} -> {id, g - d[id]} end)
    tax = div(Enum.sum(Enum.map(nets, &elem(&1, 1))) * bp + 5000, 10_000)
    t = split(tax, nets)

    for {row, {id, g}} <- Enum.zip(rows, gross) do
      assert {row.gross, row.discount, row.net, row.tax, row.total} == {g, d[id], g - d[id], t[id], g - d[id] + t[id]}
    end

    rows
  end

  defp gross(lines), do: Enum.sum(Enum.map(lines, &(&1.quantity * &1.unit_price_cents)))

  test "random invoices and refund sequences" do
    :rand.seed(:exsss, {1, 2, 3})

    for _ <- 1..600 do
      lines =
        for id <- Enum.shuffle(1..:rand.uniform(6)) do
          %{id: id, quantity: :rand.uniform(7), unit_price_cents: Enum.random([0, 1, 33, 99, 100, :rand.uniform(5000)])}
        end

      rows = check(lines, :rand.uniform(gross(lines) + 1) - 1, Enum.random([0, 1, 825, 999, 2000, 12_345]))
      row = Enum.random(rows)

      Enum.reduce_while(Stream.cycle([nil]), {0, 0}, fn _, {k, sum} ->
        if k == row.quantity do
          assert sum == row.total
          {:halt, :ok}
        else
          n = :rand.uniform(row.quantity - k)
          {:ok, c} = Pricing.refund(row, k, n)
          assert sum + c == div(row.total * (k + n), row.quantity)
          {:cont, {k + n, sum + c}}
        end
      end)
    end
  end

  test "large amounts stay exact" do
    lines = [
      %{id: 1, quantity: 3, unit_price_cents: 333_333_333_333_333},
      %{id: 2, quantity: 1, unit_price_cents: 1}
    ]

    rows = check(lines, 123_456_789_012_345, 825)
    row = hd(rows)
    assert Pricing.refund(row, 1, 1) == {:ok, div(row.total * 2, 3) - div(row.total, 3)}
  end

  test "zero and full discount, validation" do
    zero = [%{id: 1, quantity: 2, unit_price_cents: 0}, %{id: 2, quantity: 1, unit_price_cents: 0}]
    check(zero, 0, 825)
    lines = [%{id: 1, quantity: 2, unit_price_cents: 5}]
    check(lines, 10, 825)
    assert Pricing.invoice(lines, 11, 0) == {:error, :invalid_discount}
    assert Pricing.invoice(lines, -1, 0) == {:error, :invalid_discount}
    assert Pricing.invoice(zero, 1, 0) == {:error, :invalid_discount}
    row = %{quantity: 3, total: 10}

    for {a, q} <- [{0, 0}, {0, -1}, {-1, 1}, {0, 4}, {3, 1}, {2, 2}] do
      assert Pricing.refund(row, a, q) == {:error, :invalid_quantity}
    end
  end
end
