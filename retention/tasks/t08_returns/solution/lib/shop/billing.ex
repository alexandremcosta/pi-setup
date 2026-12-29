defmodule Shop.Billing do
  @moduledoc "Payments. Functions ending in `!` run inside the caller's transaction."
  alias Shop.Repo
  alias Shop.Billing.{Ledger, Payment}

  def capture!(order) do
    Repo.insert!(%Payment{org_id: order.org_id, order_id: order.id, amount_cents: order.total_cents})
    Ledger.post!(order.org_id, order.id, "capture", order.total_cents)
  end

  def partial_refund!(order, cents) do
    Ledger.post!(order.org_id, order.id, "refund", -cents)
    refunded = -Enum.sum(for e <- Ledger.entries(order.org_id, order.id), e.kind == "refund", e.account == "cash", do: e.amount_cents)
    payment = payment_for(order.org_id, order.id)
    status = if refunded >= payment.amount_cents, do: "refunded", else: "partially_refunded"
    payment |> Ecto.Changeset.change(status: status) |> Repo.update!()
  end

  def payment_for(org_id, order_id),
    do: Repo.get_by(Payment, org_id: org_id, order_id: order_id)
end
