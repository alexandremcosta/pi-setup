defmodule Shop.Billing do
  @moduledoc "Payments. Functions ending in `!` run inside the caller's transaction."
  alias Shop.Repo
  alias Shop.Billing.{Ledger, Payment}

  def capture!(order) do
    Repo.insert!(%Payment{org_id: order.org_id, order_id: order.id, amount_cents: order.total_cents})
    Ledger.post!(order.org_id, order.id, "capture", order.total_cents)
  end

  def refund!(order) do
    payment = payment_for(order.org_id, order.id)
    payment |> Ecto.Changeset.change(status: "refunded") |> Repo.update!()
    Ledger.post!(order.org_id, order.id, "refund", -payment.amount_cents)
  end

  def payment_for(org_id, order_id),
    do: Repo.get_by(Payment, org_id: org_id, order_id: order_id)
end
