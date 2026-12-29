defmodule Shop.Catalog do
  @moduledoc "Products of an organization."
  import Ecto.Query
  alias Shop.{Audit, Events, Repo, Scope}
  alias Shop.Catalog.Product

  def list_products(%Scope{org_id: org_id}, opts \\ []) do
    query = from p in Product, where: p.org_id == ^org_id, order_by: [asc: p.name, asc: p.id]
    query = if opts[:include_archived], do: query, else: where(query, [p], is_nil(p.archived_at))
    Repo.all(query)
  end

  def archive_product(%Scope{} = scope, id), do: set_archived(scope, id, DateTime.utc_now(), "product.archived")
  def restore_product(%Scope{} = scope, id), do: set_archived(scope, id, nil, "product.restored")

  defp set_archived(scope, id, value, action) do
    result =
      Repo.transaction(fn ->
        product =
          Repo.one(from p in Product, where: p.id == ^id and p.org_id == ^scope.org_id, lock: "FOR UPDATE") ||
            Repo.rollback(:not_found)

        unless Scope.admin?(scope), do: Repo.rollback(:forbidden)

        if is_nil(product.archived_at) == is_nil(value) do
          {:noop, product}
        else
          updated = product |> Ecto.Changeset.change(archived_at: value) |> Repo.update!()
          Audit.log!(scope, action, "product", id)
          {:changed, updated}
        end
      end)

    case result do
      {:ok, {:changed, p}} ->
        Events.publish(scope.org_id, :products, {:product_updated, p})
        {:ok, p}

      {:ok, {:noop, p}} ->
        {:ok, p}

      error ->
        error
    end
  end

  def search_products(%Scope{org_id: org_id}, term) do
    pattern = "%" <> String.replace(term, ~r/([\\%_])/, "\\\\\\1") <> "%"

    Repo.all(
      from p in Product,
        where: p.org_id == ^org_id and is_nil(p.archived_at) and (ilike(p.name, ^pattern) or ilike(p.sku, ^pattern)),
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
         :ok <- if(product.archived_at, do: {:error, :archived}, else: :ok),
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
