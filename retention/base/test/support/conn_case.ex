defmodule ShopWeb.ConnCase do
  use ExUnit.CaseTemplate

  using do
    quote do
      use Shop.DataCase
      import Phoenix.ConnTest
      import Phoenix.LiveViewTest
      import ShopWeb.ConnCase
      @endpoint ShopWeb.Endpoint
    end
  end

  def log_in(scope) do
    Phoenix.ConnTest.build_conn() |> Plug.Test.init_test_session(%{"user_id" => scope.user_id})
  end
end
