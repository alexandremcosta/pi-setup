defmodule ShopWeb.OrdersLive do
  use Phoenix.LiveView
  alias Shop.{Events, Money, Orders}

  @impl true
  def mount(_params, _session, socket) do
    if connected?(socket), do: Events.subscribe(socket.assigns.scope.org_id, :orders)
    {:ok, assign(socket, orders: [], status: nil, error: nil)}
  end

  @impl true
  def handle_params(params, _uri, socket) do
    status = if params["status"] in Shop.Orders.State.statuses(), do: params["status"]
    {:noreply, socket |> assign(:status, status) |> load()}
  end

  @impl true
  def handle_info({event, _order}, socket) when event in [:order_created, :order_updated],
    do: {:noreply, load(socket)}

  @impl true
  def handle_event("pay", %{"id" => id}, socket) do
    case Orders.pay_order(socket.assigns.scope, String.to_integer(id)) do
      {:ok, _} -> {:noreply, socket |> assign(:error, nil) |> load()}
      {:error, reason} -> {:noreply, assign(socket, :error, "Could not pay: #{reason}")}
    end
  end

  defp load(socket) do
    assign(socket, :orders, Orders.list_orders(socket.assigns.scope, %{status: socket.assigns.status}))
  end

  @impl true
  def render(assigns) do
    ~H"""
    <div :if={@error} id="flash-error">{@error}</div>
    <.link id="filter-all" patch="/orders">all</.link>
    <.link :for={s <- Shop.Orders.State.statuses()} id={"filter-#{s}"} patch={"/orders?status=#{s}"}>{s}</.link>
    <ul id="orders">
      <li :for={order <- @orders} id={"orders-#{order.id}"}>
        #{order.id} {order.status} {Money.format(order.total_cents)}
        <button :if={order.status == "pending"} id={"pay-#{order.id}"} phx-click="pay" phx-value-id={order.id}>Pay</button>
      </li>
    </ul>
    """
  end
end
