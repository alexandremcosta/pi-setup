defmodule Shop.HiddenTest do
  use ShopWeb.ConnCase
  alias Shop.{Audit, Cart, Catalog, Events, Inventory, Orders, Reports}

  setup do
    s = scope(org(), "admin")
    organization = Repo.get!(Shop.Accounts.Organization, s.org_id)
    p = stocked_product(s, 10, %{name: "Apple", sku: "A"})
    q = stocked_product(s, 10, %{name: "Banana", sku: "B"})
    %{s: s, member: scope(organization), p: p, q: q}
  end

  defp ids(list), do: Enum.map(list, & &1.id)
  defp stock(s, p), do: (fn x -> {x.on_hand, x.reserved} end).(Inventory.get_stock(s.org_id, p.id))

  test "access, idempotency, audit, events", %{s: s, member: m, p: p} do
    assert Catalog.archive_product(m, p.id) == {:error, :forbidden}
    assert Catalog.restore_product(m, p.id) == {:error, :forbidden}
    other = scope(org("Other"), "admin")
    assert Catalog.archive_product(other, p.id) == {:error, :not_found}
    Events.subscribe(s.org_id, :products)
    assert {:ok, %{archived_at: nil}} = Catalog.restore_product(s, p.id)
    assert Audit.list(s) == []
    refute_receive {:product_updated, _}, 50
    assert {:ok, a} = Catalog.archive_product(s, p.id)
    assert a.archived_at
    assert_receive {:product_updated, _}
    assert {:ok, again} = Catalog.archive_product(s, p.id)
    assert again.archived_at == a.archived_at
    refute_receive {:product_updated, _}, 50
    assert {:ok, %{archived_at: nil}} = Catalog.restore_product(s, p.id)
    assert_receive {:product_updated, _}
    assert Enum.map(Audit.list(s), &{&1.action, &1.subject_type, &1.subject_id}) == [{"product.archived", "product", p.id}, {"product.restored", "product", p.id}]
  end

  test "hidden everywhere products are picked", %{s: s, p: p, q: q} do
    {:ok, _} = Catalog.archive_product(s, p.id)
    assert ids(Catalog.list_products(s)) == [q.id]
    assert ids(Catalog.list_products(s, include_archived: true)) == [p.id, q.id]
    assert Catalog.search_products(s, "App") == []
    assert Catalog.search_products(s, "A") |> ids() == [q.id]
    assert Enum.map(Reports.low_stock(s, 100), & &1.sku) == ["B"]
    assert Catalog.update_product(s, p.id, %{name: "New"}) == {:error, :archived}
    assert Inventory.receive_stock(s.org_id, p.id, 5) == {:error, :archived}
    assert Orders.create_order(s, [{q.id, 1}, {p.id, 1}]) == {:error, :archived}
    assert {stock(s, p), stock(s, q)} == {{10, 0}, {10, 0}}
    assert Repo.aggregate(Orders.Order, :count) == 0
    {:ok, _} = Catalog.restore_product(s, p.id)
    assert {:ok, _} = Orders.create_order(s, [{p.id, 1}])
    assert {:ok, _} = Inventory.receive_stock(s.org_id, p.id, 5)
  end

  test "history keeps working", %{s: s, p: p} do
    {:ok, o} = Orders.create_order(s, [{p.id, 2}])
    {:ok, o2} = Orders.create_order(s, [{p.id, 1}])
    {:ok, _} = Catalog.archive_product(s, p.id)
    assert {:ok, _} = Orders.pay_order(s, o.id)
    assert {:ok, _} = Orders.ship_order(s, o.id)
    assert {:ok, _} = Orders.pay_order(s, o2.id)
    assert [%{sku: "A", units: 3, revenue_cents: 1500}] = Reports.sales_by_product(s)
  end

  test "reorder", %{s: s, p: p, q: q} do
    {:ok, o} = Orders.create_order(s, [{p.id, 2}, {q.id, 1}])
    {:ok, only} = Orders.create_order(s, [{p.id, 1}])
    assert {:ok, n, []} = Cart.reorder(s, o.id)
    assert n.total_cents == 1500
    {:ok, _} = Catalog.archive_product(s, p.id)
    assert {:ok, n2, skipped} = Cart.reorder(s, o.id)
    assert skipped == [p.id]
    assert Enum.map(n2.line_items, &{&1.product_id, &1.quantity}) == [{q.id, 1}]
    count = Repo.aggregate(Orders.Order, :count)
    assert Cart.reorder(s, only.id) == {:error, :archived}
    assert Repo.aggregate(Orders.Order, :count) == count
    assert Cart.reorder(scope(org("Other")), o.id) == {:error, :not_found}
  end

  test "open catalog page follows changes and search", %{s: s, p: p, q: q} do
    {:ok, view, _} = live(log_in(s), "/catalog")
    {:ok, searched, _} = live(log_in(s), "/catalog")
    searched |> element("#search") |> render_change(%{"term" => "Ban"})
    {:ok, _} = Catalog.archive_product(s, p.id)
    refute has_element?(view, "#products-#{p.id}")
    assert has_element?(view, "#products-#{q.id}")
    {:ok, _} = Catalog.restore_product(s, p.id)
    assert has_element?(view, "#products-#{p.id}")
    refute has_element?(searched, "#products-#{p.id}")
    {:ok, _} = Catalog.archive_product(s, q.id)
    refute has_element?(searched, "#products-#{q.id}")
    {:ok, _} = Catalog.restore_product(s, q.id)
    assert has_element?(searched, "#products-#{q.id}")
    refute has_element?(searched, "#products-#{p.id}")
    {:ok, fresh, _} = live(log_in(s), "/catalog")
    assert has_element?(fresh, "#products-#{p.id}")
  end
end
