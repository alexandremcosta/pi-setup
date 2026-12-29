defmodule ShopWeb.CatalogLive do
  use Phoenix.LiveView
  alias Shop.{Catalog, Money}

  @impl true
  def mount(_params, _session, socket) do
    if connected?(socket), do: Shop.Events.subscribe(socket.assigns.scope.org_id, :products)

    {:ok,
     socket
     |> assign(:term, "")
     |> assign(:products, Catalog.list_products(socket.assigns.scope))}
  end

  @impl true
  def handle_info({:product_updated, _}, socket) do
    {:noreply, assign(socket, :products, Catalog.search_products(socket.assigns.scope, socket.assigns.term))}
  end

  @impl true
  def handle_event("search", %{"term" => term}, socket) do
    {:noreply,
     socket
     |> assign(:term, term)
     |> assign(:products, Catalog.search_products(socket.assigns.scope, term))}
  end

  @impl true
  def render(assigns) do
    ~H"""
    <form id="search" phx-change="search"><input name="term" value={@term} /></form>
    <ul id="products">
      <li :for={p <- @products} id={"products-#{p.id}"}>{p.sku} {p.name} {Money.format(p.price_cents)}</li>
    </ul>
    """
  end
end
