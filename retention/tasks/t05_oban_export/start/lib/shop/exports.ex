defmodule Shop.Exports do
  alias Shop.{Repo, Scope}
  alias Shop.Exports.Export
  alias Shop.Workers.ExportWorker

  def request_export(%Scope{} = scope, key) do
    export = Repo.insert!(%Export{org_id: scope.org_id, user_id: scope.user_id, key: key})
    Oban.insert!(ExportWorker.new(%{"export_id" => export.id}))
    {:ok, export}
  end
end
