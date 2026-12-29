defmodule Shop.Wallets do
  import Ecto.Query
  alias Shop.{Audit, Events, Repo, Scope}
  alias Shop.Wallets.{Transfer, Wallet}

  def transfer(%Scope{} = scope, from_id, to_id, amount, key) do
    result =
      Repo.transaction(fn ->
        Repo.query!("select pg_advisory_xact_lock(hashtext($1))", ["#{scope.org_id}:#{key}"])

        case Repo.get_by(Transfer, org_id: scope.org_id, key: key) do
          nil -> {:new, apply!(scope, from_id, to_id, amount, key)}
          %{from_wallet_id: ^from_id, to_wallet_id: ^to_id, amount_cents: ^amount} = t -> {:replay, t}
          _ -> Repo.rollback(:key_conflict)
        end
      end)

    case result do
      {:ok, {:new, t}} ->
        Events.publish(scope.org_id, :wallets, {:wallet_transferred, t})
        {:ok, t}

      {:ok, {:replay, t}} ->
        {:ok, t}

      error ->
        error
    end
  end

  defp apply!(scope, from_id, to_id, amount, key) do
    unless is_integer(amount) and amount > 0, do: Repo.rollback(:invalid_amount)
    if from_id == to_id, do: Repo.rollback(:same_account)

    wallets =
      Repo.all(from w in Wallet, where: w.org_id == ^scope.org_id and w.id in ^[from_id, to_id], order_by: w.id, lock: "FOR UPDATE")
      |> Map.new(&{&1.id, &1})

    from = wallets[from_id] || Repo.rollback(:not_found)
    wallets[to_id] || Repo.rollback(:not_found)
    unless Scope.can_manage?(scope, from), do: Repo.rollback(:forbidden)
    if from.balance_cents < amount, do: Repo.rollback(:insufficient_funds)

    Repo.update_all(from(w in Wallet, where: w.id == ^from_id), inc: [balance_cents: -amount])
    Repo.update_all(from(w in Wallet, where: w.id == ^to_id), inc: [balance_cents: amount])
    t = Repo.insert!(%Transfer{org_id: scope.org_id, key: key, from_wallet_id: from_id, to_wallet_id: to_id, amount_cents: amount})
    Audit.log!(scope, "wallet.transferred", "transfer", t.id)
    t
  end
end
