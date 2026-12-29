defmodule Shop.VisibleTest do
  use Shop.DataCase

  test "normalizes the sku" do
    {:ok, product} = Shop.Catalog.create_product(scope(), %{sku: " ab-1 ", name: "Pen", price_cents: 1})
    assert product.sku == "AB-1"
  end
end
