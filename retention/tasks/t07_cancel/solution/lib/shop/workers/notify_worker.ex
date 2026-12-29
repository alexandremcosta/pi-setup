defmodule Shop.Workers.NotifyWorker do
  @moduledoc """
  Job conventions for this project: enqueue inside the transaction that makes the
  job necessary; args carry ids only (string keys), always including `org_id`;
  workers reload records scoped by `org_id`; a job whose record no longer exists
  returns `{:cancel, :not_found}`; performing a job twice has the effect of once.
  """
  use Oban.Worker, queue: :notifications, max_attempts: 5

  alias Shop.{Notifications, Repo}
  alias Shop.Orders.Order

  def enqueue!(order, kind) do
    %{"org_id" => order.org_id, "order_id" => order.id, "kind" => kind}
    |> new()
    |> Oban.insert!()
  end

  @impl Oban.Worker
  def perform(%Oban.Job{args: %{"org_id" => org_id, "order_id" => order_id, "kind" => kind}}) do
    case Repo.get_by(Order, id: order_id, org_id: org_id) do
      nil ->
        {:cancel, :not_found}

      %{status: "cancelled"} when kind == "paid" ->
        :ok

      order ->
        {:ok, _} = Notifications.deliver(org_id, order.user_id, order.id, kind)
        :ok
    end
  end
end
