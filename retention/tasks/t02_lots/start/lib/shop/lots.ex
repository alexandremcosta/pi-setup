defmodule Shop.Lots do
  import Ecto.Query
  alias Shop.{Repo, Scope}
  alias Shop.Lots.{Allocation, Lot}

  def allocate(%Scope{org_id: org_id}, order_id, lines, _opts \\ []) do
    allocations =
      for {product_id, quantity} <- lines do
        lot =
          Repo.one(
            from l in Lot,
              where: l.product_id == ^product_id and l.remaining >= ^quantity,
              order_by: [asc: l.expires_on],
              limit: 1
          )

        Repo.update_all(from(l in Lot, where: l.id == ^lot.id), inc: [remaining: -quantity])

        Repo.insert!(%Allocation{
          org_id: org_id,
          order_id: order_id,
          product_id: product_id,
          lot_id: lot.id,
          quantity: quantity
        })
      end

    {:ok, allocations}
  end

  def release(%Scope{org_id: org_id}, order_id) do
    {count, _} =
      Repo.delete_all(from a in Allocation, where: a.org_id == ^org_id and a.order_id == ^order_id)

    {:ok, count}
  end
end
