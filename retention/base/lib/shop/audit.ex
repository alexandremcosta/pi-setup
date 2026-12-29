defmodule Shop.Audit do
  @moduledoc """
  Every successful state change made on behalf of a user writes exactly one audit
  entry in the same transaction as the change. Actions are named
  "<subject>.<past tense verb>", for example "order.paid" or "order.cancelled".
  """
  import Ecto.Query
  alias Shop.{Repo, Scope}
  alias Shop.Audit.Entry

  def log!(%Scope{} = scope, action, subject_type, subject_id) do
    Repo.insert!(%Entry{
      org_id: scope.org_id,
      user_id: scope.user_id,
      action: action,
      subject_type: subject_type,
      subject_id: subject_id
    })
  end

  def list(%Scope{org_id: org_id}) do
    Repo.all(from e in Entry, where: e.org_id == ^org_id, order_by: [asc: e.id])
  end
end
