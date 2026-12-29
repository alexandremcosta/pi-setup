defmodule ShopWeb.OrdersLive do
  use Phoenix.LiveView
  alias Shop.{Money, Orders}

  @impl true
  def mount(_params, _session, socket) do
    {:ok, assign(socket, orders: Orders.list_orders(socket.assigns.scope), error: nil)}
  end

  @impl true
  def handle_event("pay", %{"id" => id}, socket) do
    case Orders.pay_order(socket.assigns.scope, String.to_integer(id)) do
      {:ok, _} -> {:noreply, assign(socket, :orders, Orders.list_orders(socket.assigns.scope))}
      {:error, _} -> {:noreply, socket}
    end
  end

  def handle_event("cancel", %{"id" => id}, socket) do
    case Orders.cancel_order(socket.assigns.scope, String.to_integer(id)) do
      {:ok, _} -> {:noreply, assign(socket, orders: Orders.list_orders(socket.assigns.scope), error: nil)}
      {:error, reason} -> {:noreply, assign(socket, :error, "Could not cancel: #{reason}")}
    end
  end

  @impl true
  def render(assigns) do
    ~H"""
    <div :if={@error} id="flash-error">{@error}</div>
    <ul id="orders">
      <li :for={order <- @orders} id={"orders-#{order.id}"}>
        #{order.id} {order.status} {Money.format(order.total_cents)}
        <button :if={order.status == "pending"} id={"pay-#{order.id}"} phx-click="pay" phx-value-id={order.id}>Pay</button>
        <button :if={order.status in ["pending", "paid"] and Shop.Scope.can_manage?(@scope, order)} id={"cancel-#{order.id}"} phx-click="cancel" phx-value-id={order.id}>Cancel</button>
      </li>
    </ul>
    """
  end
end
