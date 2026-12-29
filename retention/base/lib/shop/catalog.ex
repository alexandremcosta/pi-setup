defmodule Shop.Catalog do
  @moduledoc "Products of an organization."
  import Ecto.Query
  alias Shop.{Audit, Events, Repo, Scope}
  alias Shop.Catalog.Product

  def list_products(%Scope{org_id: org_id}) do
    Repo.all(from p in Product, where: p.org_id == ^org_id, order_by: [asc: p.name, asc: p.id])
  end

  def search_products(%Scope{org_id: org_id}, term) do
    pattern = "%" <> String.replace(term, ~r/([\\%_])/, "\\\\\\1") <> "%"

    Repo.all(
      from p in Product,
        where: p.org_id == ^org_id and (ilike(p.name, ^pattern) or ilike(p.sku, ^pattern)),
        order_by: [asc: p.name, asc: p.id]
    )
  end

  def fetch_product(%Scope{org_id: org_id}, id) do
    case Repo.get_by(Product, id: id, org_id: org_id) do
      nil -> {:error, :not_found}
      product -> {:ok, product}
    end
  end

  def create_product(%Scope{} = scope, attrs) do
    %Product{org_id: scope.org_id} |> Product.changeset(attrs) |> Repo.insert()
  end

  def update_product(%Scope{} = scope, id, attrs) do
    with {:ok, product} <- fetch_product(scope, id),
         {:ok, updated} <- update_and_audit(scope, product, attrs) do
      Events.publish(scope.org_id, :products, {:product_updated, updated})
      {:ok, updated}
    end
  end

  defp update_and_audit(scope, product, attrs) do
    Repo.transaction(fn ->
      case product |> Product.changeset(attrs) |> Repo.update() do
        {:ok, updated} ->
          Audit.log!(scope, "product.updated", "product", updated.id)
          updated

        {:error, changeset} ->
          Repo.rollback(changeset)
      end
    end)
  end
end
