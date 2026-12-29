defmodule ShopWeb.OrdersLive do
  use Phoenix.LiveView
  alias Shop.{Money, Orders}

  @impl true
  def mount(_params, _session, socket) do
    currency = Shop.Repo.get!(Shop.Accounts.Organization, socket.assigns.scope.org_id).currency
    {:ok, assign(socket, orders: Orders.list_orders(socket.assigns.scope), currency: currency)}
  end

  @impl true
  def handle_event("pay", %{"id" => id}, socket) do
    case Orders.pay_order(socket.assigns.scope, String.to_integer(id)) do
      {:ok, _} -> {:noreply, assign(socket, :orders, Orders.list_orders(socket.assigns.scope))}
      {:error, _} -> {:noreply, socket}
    end
  end

  @impl true
  def render(assigns) do
    ~H"""
    <ul id="orders">
      <li :for={order <- @orders} id={"orders-#{order.id}"}>
        #{order.id} {order.status} {Money.format(order.total_cents)} {order.currency || @currency}
        <button :if={order.status == "pending"} id={"pay-#{order.id}"} phx-click="pay" phx-value-id={order.id}>Pay</button>
      </li>
    </ul>
    """
  end
end
