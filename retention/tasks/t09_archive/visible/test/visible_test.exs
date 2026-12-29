defmodule Shop.VisibleTest do
  use Shop.DataCase
  alias Shop.{Catalog, Orders}

  test "an archived product is hidden and cannot be ordered" do
    scope = scope(org(), "admin")
    p = stocked_product(scope)
    assert {:ok, _} = Catalog.archive_product(scope, p.id)
    assert Catalog.list_products(scope) == []
    assert Orders.create_order(scope, [{p.id, 1}]) == {:error, :archived}
  end
end
