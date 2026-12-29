defmodule Shop.Exports do
  alias Shop.{Audit, Repo, Scope}
  alias Shop.Exports.Export
  alias Shop.Workers.ExportWorker

  def request_export(%Scope{} = scope, key) do
    if Scope.admin?(scope) do
      Repo.transaction(fn ->
        export =
          Repo.insert!(%Export{org_id: scope.org_id, user_id: scope.user_id, key: key},
            on_conflict: :nothing, conflict_target: [:org_id, :key])

        if export.id do
          Audit.log!(scope, "export.requested", "export", export.id)
          Oban.insert!(ExportWorker.new(%{"org_id" => scope.org_id, "export_id" => export.id}))
          export
        else
          Repo.get_by!(Export, org_id: scope.org_id, key: key)
        end
      end)
    else
      {:error, :forbidden}
    end
  end
end
