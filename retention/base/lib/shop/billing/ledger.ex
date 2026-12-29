defmodule Shop.Billing.Ledger do
  @moduledoc """
  Append-only double-entry ledger. Entries are never updated or deleted; a mistake
  or a reversal is a new pair of entries. Every posting sums to zero.

  | event   | kind      | cash    | revenue |
  |---------|-----------|---------|---------|
  | capture | "capture" | +amount | -amount |
  | refund  | "refund"  | -amount | +amount |
  """
  import Ecto.Query
  alias Shop.Repo
  alias Shop.Billing.LedgerEntry

  def post!(org_id, order_id, kind, cash_cents) do
    for {account, amount} <- [{"cash", cash_cents}, {"revenue", -cash_cents}] do
      Repo.insert!(%LedgerEntry{
        org_id: org_id,
        order_id: order_id,
        account: account,
        kind: kind,
        amount_cents: amount
      })
    end
  end

  def balance(org_id, account) do
    Repo.one(
      from e in LedgerEntry,
        where: e.org_id == ^org_id and e.account == ^account,
        select: type(coalesce(sum(e.amount_cents), 0), :integer)
    )
  end

  def entries(org_id, order_id) do
    Repo.all(
      from e in LedgerEntry,
        where: e.org_id == ^org_id and e.order_id == ^order_id,
        order_by: [asc: e.id]
    )
  end
end
