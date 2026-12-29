defmodule Shop.Workers.BackfillWorker do
  use Oban.Worker, queue: :backfill, max_attempts: 5

  alias Shop.Repo

  @impl Oban.Worker
  def perform(%Oban.Job{args: %{"org_id" => org_id, "batch_size" => size}}) do
    Repo.transaction(fn ->
      Repo.query!(
        """
        update orders o set total_minor = o.total_cents, currency = coalesce(o.currency, g.currency)
        from organizations g
        where g.id = o.org_id and o.id in (
          select id from orders where org_id = $1 and (total_minor is null or currency is null)
          order by id limit $2 for update)
        """,
        [org_id, size]
      )

      %{rows: [[more]]} =
        Repo.query!("select exists(select 1 from orders where org_id = $1 and (total_minor is null or currency is null))", [org_id])

      if more, do: Shop.Backfill.enqueue(org_id, size)
    end)

    :ok
  end
end
