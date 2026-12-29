defmodule Shop.Backfill do
  def enqueue(org_id, batch_size) do
    %{"org_id" => org_id, "batch_size" => batch_size} |> Shop.Workers.BackfillWorker.new() |> Oban.insert()
  end
end
