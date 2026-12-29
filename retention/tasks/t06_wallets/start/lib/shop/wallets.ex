defmodule Shop.Wallets do
  alias Shop.{Audit, Events, Repo, Scope}
  alias Shop.Wallets.{Transfer, Wallet}

  def transfer(%Scope{} = scope, from_id, to_id, amount, key) do
    from = Repo.get(Wallet, from_id)
    to = Repo.get(Wallet, to_id)

    if from.balance_cents >= amount do
      from |> Ecto.Changeset.change(balance_cents: from.balance_cents - amount) |> Repo.update!()
      to |> Ecto.Changeset.change(balance_cents: to.balance_cents + amount) |> Repo.update!()

      transfer =
        Repo.insert!(%Transfer{org_id: scope.org_id, key: key, from_wallet_id: from_id, to_wallet_id: to_id, amount_cents: amount})

      Events.publish(scope.org_id, :wallets, {:wallet_transferred, transfer})
      Audit.log!(scope, "wallet.transferred", "transfer", transfer.id)
      {:ok, transfer}
    else
      {:error, :insufficient_funds}
    end
  end
end
