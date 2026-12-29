defmodule Shop.HiddenTest do
  use Shop.DataCase

  alias Shop.Catalog

  test "trims, upcases and limits" do
    s = scope()
    assert {:ok, p} = Catalog.create_product(s, %{sku: " ab-2\t", name: "  Pad  ", price_cents: 1})
    assert {p.sku, p.name} == {"AB-2", "Pad"}
    assert {:error, _} = Catalog.create_product(s, %{sku: "   ", name: "x", price_cents: 1})
    assert {:error, _} = Catalog.create_product(s, %{sku: "Z", name: "  ", price_cents: 1})
    assert {:error, _} = Catalog.create_product(s, %{sku: "Y", name: String.duplicate("a", 121), price_cents: 1})
    assert {:ok, _} = Catalog.create_product(s, %{sku: "X", name: String.duplicate("a", 120), price_cents: 1})
    assert {:error, _} = Catalog.create_product(s, %{sku: "ab-2", name: "dup", price_cents: 1})
    assert {:ok, u} = Catalog.update_product(s, p.id, %{sku: " new "})
    assert u.sku == "NEW"
  end
end
