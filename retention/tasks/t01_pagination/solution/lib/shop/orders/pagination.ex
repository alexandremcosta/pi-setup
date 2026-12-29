defmodule Shop.Orders.Pagination do
  import Ecto.Query
  alias Shop.{Repo, Scope}
  alias Shop.Orders.Order

  def page(%Scope{org_id: org_id}, opts) do
    limit = opts |> Keyword.get(:limit) |> Kernel.||(20) |> max(1) |> min(100)
    base = from o in Order, where: o.org_id == ^org_id
    base = if s = opts[:status], do: where(base, [o], o.status == ^s), else: base

    with {:ok, cursor, dir} <- position(opts) do
      entries = fetch(base, cursor, dir, limit)

      {prev, next} =
        case entries do
          [] ->
            {nil, nil}

          _ ->
            first = hd(entries)
            last = List.last(entries)

            {if(Repo.exists?(newer(base, {first.inserted_at, first.id})), do: encode(first)),
             if(Repo.exists?(older(base, {last.inserted_at, last.id})), do: encode(last))}
        end

      {:ok, %{entries: entries, next_cursor: next, prev_cursor: prev}}
    end
  end

  defp position(opts) do
    cond do
      c = opts[:after] -> with {:ok, k} <- decode(c), do: {:ok, k, :older}
      c = opts[:before] -> with {:ok, k} <- decode(c), do: {:ok, k, :newer}
      true -> {:ok, nil, :older}
    end
  end

  defp fetch(q, nil, _, limit), do: desc(q) |> limit(^limit) |> Repo.all()
  defp fetch(q, c, :older, limit), do: older(q, c) |> desc() |> limit(^limit) |> Repo.all()

  defp fetch(q, c, :newer, limit) do
    newer(q, c) |> order_by([o], asc: o.inserted_at, asc: o.id) |> limit(^limit) |> Repo.all() |> Enum.reverse()
  end

  defp desc(q), do: order_by(q, [o], desc: o.inserted_at, desc: o.id)
  defp older(q, {at, id}), do: where(q, [o], o.inserted_at < ^at or (o.inserted_at == ^at and o.id < ^id))
  defp newer(q, {at, id}), do: where(q, [o], o.inserted_at > ^at or (o.inserted_at == ^at and o.id > ^id))

  defp encode(o), do: Base.url_encode64("v1|#{DateTime.to_unix(o.inserted_at, :microsecond)}|#{o.id}|ok")

  defp decode(c) do
    with true <- is_binary(c),
         {:ok, raw} <- Base.url_decode64(c),
         ["v1", at, id, "ok"] <- String.split(raw, "|"),
         {at, ""} <- Integer.parse(at),
         {id, ""} <- Integer.parse(id),
         true <- id > 0 and id < 9_000_000_000_000,
         {:ok, at} <- DateTime.from_unix(at, :microsecond) do
      {:ok, {at, id}}
    else
      _ -> {:error, :invalid_cursor}
    end
  end
end
