defmodule ShopWeb.Router do
  use Phoenix.Router
  import Plug.Conn
  import Phoenix.LiveView.Router

  pipeline :browser do
    plug :fetch_session
  end

  scope "/", ShopWeb do
    pipe_through :browser

    live_session :authenticated, on_mount: ShopWeb.Auth do
      live "/orders", OrdersLive
      live "/catalog", CatalogLive
    end
  end
end
