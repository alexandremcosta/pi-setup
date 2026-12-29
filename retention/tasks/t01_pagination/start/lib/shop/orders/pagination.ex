defmodule Shop.Orders.Pagination do
  @moduledoc "Order history pages."
  import Ecto.Query
  alias Shop.{Repo, Scope}
  alias Shop.Orders.Order

  def page(%Scope{org_id: org_id}, opts) do
    limit = Keyword.get(opts, :limit, 20)

    query =
      from o in Order, where: o.org_id == ^org_id, order_by: [desc: o.inserted_at], limit: ^limit

    query =
      case opts[:after] do
        nil -> query
        cursor ->
          {:ok, at, _} = DateTime.from_iso8601(cursor)
          where(query, [o], o.inserted_at < ^at)
      end

    entries = Repo.all(query)
    last = List.last(entries)

    {:ok,
     %{entries: entries, next_cursor: last && DateTime.to_iso8601(last.inserted_at), prev_cursor: nil}}
  end
end
