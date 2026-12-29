defmodule Shop.Workers.ExportWorker do
  use Oban.Worker, queue: :exports, max_attempts: 3

  import Ecto.Query
  alias Shop.Repo
  alias Shop.Exports.Export

  @impl Oban.Worker
  def perform(%Oban.Job{args: %{"org_id" => org_id, "export_id" => id}} = job) do
    case Repo.get_by(Export, id: id, org_id: org_id) do
      nil -> {:cancel, :not_found}
      %{status: "done"} -> :ok
      export -> run(export, job)
    end
  end

  defp run(export, job) do
    with {:ok, export} <- store(export),
         {:ok, export} <- mail(export) do
      update!(export, status: "done")
      :ok
    else
      {:error, reason} ->
        if job.attempt >= job.max_attempts, do: update!(export, status: "failed")
        {:error, reason}
    end
  end

  defp store(%{stored: true} = e), do: {:ok, e}

  defp store(e) do
    rows = Repo.all(from o in Shop.Orders.Order, where: o.org_id == ^e.org_id, order_by: o.id)
    csv = ["id,status,total_cents" | Enum.map(rows, &"#{&1.id},#{&1.status},#{&1.total_cents}")] |> Enum.join("\n")
    storage = Application.get_env(:shop, :storage, Shop.Storage)

    case storage.put("exports/#{e.org_id}/#{e.id}.csv", csv) do
      :ok -> {:ok, update!(e, stored: true)}
      error -> error
    end
  end

  defp mail(%{mailed: true} = e), do: {:ok, e}

  defp mail(e) do
    mailer = Application.get_env(:shop, :mailer, Shop.Mailer)

    case mailer.deliver(e.org_id, e.user_id, "Export ready") do
      :ok -> {:ok, update!(e, mailed: true)}
      error -> error
    end
  end

  defp update!(export, changes) do
    Repo.get!(Export, export.id) |> Ecto.Changeset.change(changes) |> Repo.update!()
  end
end
