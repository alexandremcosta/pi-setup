defmodule Shop.VisibleTest do
  use Shop.DataCase
  alias Shop.{Exports, Workers.ExportWorker}

  test "one export per key" do
    scope = scope(org(), "admin")
    {:ok, a} = Exports.request_export(scope, "jan")
    {:ok, b} = Exports.request_export(scope, "jan")
    assert a.id == b.id
    assert length(all_enqueued(worker: ExportWorker)) == 1
  end
end
