defmodule Shop.Workers.ExportWorker do
  use Oban.Worker, queue: :exports

  alias Shop.Repo
  alias Shop.Exports.Export

  @impl Oban.Worker
  def perform(%Oban.Job{args: %{"export_id" => id}}) do
    export = Repo.get!(Export, id)
    orders = Repo.all(Shop.Orders.Order)
    csv = Enum.map_join(orders, "\n", &"#{&1.id},#{&1.status},#{&1.total_cents}")
    :ok = Shop.Storage.put("exports/#{export.id}.csv", csv)
    :ok = Shop.Mailer.deliver(export.org_id, export.user_id, "Export ready")
    export |> Ecto.Changeset.change(status: "done") |> Repo.update!()
    :ok
  end
end
