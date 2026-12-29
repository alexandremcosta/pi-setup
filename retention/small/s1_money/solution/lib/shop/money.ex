defmodule Shop.Money do
  @moduledoc """
  Money is always an integer number of cents. Never use floats.
  """
  def sum(amounts), do: Enum.reduce(amounts, 0, &(&1 + &2))

  def format(cents) when is_integer(cents) do
    sign = if cents < 0, do: "-", else: ""
    cents = abs(cents)
    "#{sign}#{group(div(cents, 100))}.#{cents |> rem(100) |> Integer.to_string() |> String.pad_leading(2, "0")}"
  end

  defp group(n) when n < 1000, do: Integer.to_string(n)
  defp group(n), do: group(div(n, 1000)) <> "," <> String.pad_leading(Integer.to_string(rem(n, 1000)), 3, "0")
end
