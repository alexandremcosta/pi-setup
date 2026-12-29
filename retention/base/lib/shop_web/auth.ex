defmodule ShopWeb.Auth do
  @moduledoc "Assigns `socket.assigns.scope` from the session. The only source of the caller's identity."
  import Phoenix.Component, only: [assign: 3]

  def on_mount(:default, _params, %{"user_id" => user_id}, socket) do
    user = Shop.Repo.get!(Shop.Accounts.User, user_id)
    {:cont, assign(socket, :scope, Shop.Scope.for_user(user))}
  end

  def on_mount(:default, _params, _session, socket), do: {:halt, socket}
end
