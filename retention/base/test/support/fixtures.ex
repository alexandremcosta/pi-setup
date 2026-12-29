defmodule Shop.Fixtures do
  alias Shop.{Catalog, Inventory, Repo, Scope}
  alias Shop.Accounts.{Organization, User}

  def org(name \\ "Acme"), do: Repo.insert!(%Organization{name: name})

  def user(org, role \\ "member") do
    Repo.insert!(%User{org_id: org.id, email: "u#{System.unique_integer([:positive])}@example.test", role: role})
  end

  def scope(org \\ org(), role \\ "member"), do: Scope.for_user(user(org, role))

  def product(scope, attrs \\ %{}) do
    n = System.unique_integer([:positive])
    {:ok, product} =
      Catalog.create_product(scope, Map.merge(%{sku: "SKU-#{n}", name: "Item #{n}", price_cents: 500}, attrs))

    product
  end

  def stocked_product(scope, quantity \\ 10, attrs \\ %{}) do
    product = product(scope, attrs)
    {:ok, _} = Inventory.receive_stock(scope.org_id, product.id, quantity)
    product
  end
end
