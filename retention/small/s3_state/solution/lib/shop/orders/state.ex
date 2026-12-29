defmodule Shop.Orders.State do
  @moduledoc """
  Allowed order status changes. Anything else is `{:error, :invalid_state}`.

      pending -> paid -> shipped
      pending -> cancelled
      paid    -> cancelled
  """
  @transitions %{"pending" => ~w(paid cancelled), "paid" => ~w(shipped cancelled)}

  def statuses, do: ~w(pending paid shipped cancelled)
  def allowed?(from, to), do: to in Map.get(@transitions, from, [])

  def next(status), do: Map.get(@transitions, status, [])
  def terminal?(status), do: status in statuses() and next(status) == []
end
