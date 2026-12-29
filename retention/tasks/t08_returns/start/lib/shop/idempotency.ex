defmodule Shop.Idempotency do
  @moduledoc """
  Makes a retried request safe. Keys are scoped by organization and operation.

  Inside the operation's transaction, call `claim!/3` before anything else:

    * `:new` - do the work, then `complete!/4` with the id of the result;
    * `{:done, result_id}` - return the earlier result without repeating anything.

  A concurrent claim of the same key waits for the first transaction. If that
  transaction rolls back, the key is free again.
  """
  import Ecto.Query
  alias Shop.Repo

  def claim!(org_id, operation, key) do
    {count, _} =
      Repo.insert_all("idempotency_keys", [%{org_id: org_id, operation: operation, key: key}],
        on_conflict: :nothing
      )

    case count do
      1 -> :new
      0 -> {:done, Repo.one!(from(k in query(org_id, operation, key), select: k.result_id))}
    end
  end

  def complete!(org_id, operation, key, result_id),
    do: Repo.update_all(query(org_id, operation, key), set: [result_id: result_id])

  defp query(org_id, operation, key) do
    from k in "idempotency_keys",
      where: k.org_id == ^org_id and k.operation == ^operation and k.key == ^key
  end
end
