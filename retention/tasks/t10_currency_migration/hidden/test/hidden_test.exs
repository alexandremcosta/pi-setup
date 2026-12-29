defmodule Shop.HiddenTest do
  use ShopWeb.ConnCase
  alias Shop.{Backfill, Orders, Workers.BackfillWorker}

  setup do
    s = scope()
    other = scope(org("Other"))
    set_currency(s, "EUR")
    set_currency(other, "JPY")
    %{s: s, other: other}
  end

  defp set_currency(s, c), do: Repo.query!("update organizations set currency = $2 where id = $1", [s.org_id, c])

  defp legacy_insert(s, cents) do
    %{rows: [[id]]} =
      Repo.query!(
        "insert into orders (org_id, user_id, status, total_cents, inserted_at, updated_at) values ($1, $2, 'pending', $3, '2026-01-01', '2026-01-01') returning id",
        [s.org_id, s.user_id, cents]
      )

    id
  end

  defp row(id), do: Repo.query!("select total_cents, total_minor, currency from orders where id = $1", [id]).rows |> hd()

  # Rows that predate the expand migration.
  defp unfill(ids) do
    Repo.transaction(fn ->
      Repo.query!("alter table orders disable trigger user")
      Repo.query!("update orders set total_minor = null, currency = null where id = any($1)", [ids])
      Repo.query!("alter table orders enable trigger user")
    end)
  end

  defp unfilled(s), do: Repo.query!("select count(*) from orders where org_id = $1 and (total_minor is null or currency is null)", [s.org_id]).rows |> hd() |> hd()

  test "columns", _ do
    cols = Repo.query!("select table_name, column_name, data_type, is_nullable, column_default from information_schema.columns where column_name in ('currency','total_minor','total_cents')").rows
    map = Map.new(cols, fn [t, c, type, null, default] -> {{t, c}, {type, null, default}} end)
    assert {_, "NO", "'USD'" <> _} = map[{"organizations", "currency"}]
    assert {"bigint", "YES", nil} = map[{"orders", "total_minor"}]
    assert {_, "YES", nil} = map[{"orders", "currency"}]
    assert map[{"orders", "total_cents"}]
  end

  test "legacy writes stay in step", %{s: s, other: other} do
    a = legacy_insert(s, 100)
    b = legacy_insert(other, 200)
    assert row(a) == [100, 100, "EUR"]
    assert row(b) == [200, 200, "JPY"]
    set_currency(s, "GBP")
    Repo.query!("update orders set total_cents = 150 where id = $1", [a])
    assert row(a) == [150, 150, "EUR"]
    Repo.query!("update orders set status = 'paid' where id = $1", [a])
    assert row(a) == [150, 150, "EUR"]
    unfill([b])
    Repo.query!("update orders set total_cents = 250 where id = $1", [b])
    assert row(b) == [250, 250, "JPY"]
  end

  test "new code writes", %{s: s} do
    p = stocked_product(s)
    {:ok, o} = Orders.create_order(s, [{p.id, 2}])
    assert row(o.id) == [1000, 1000, "EUR"]
  end

  test "backfill in bounded resumable batches", %{s: s, other: other} do
    ids = for i <- 1..7, do: legacy_insert(s, i)
    foreign = legacy_insert(other, 9)
    unfill(ids ++ [foreign])
    {:ok, _} = Backfill.enqueue(s.org_id, 3)
    [job] = all_enqueued(worker: BackfillWorker)
    assert job.args["org_id"] == s.org_id
    assert BackfillWorker.perform(job) == :ok
    assert unfilled(s) == 4
    assert BackfillWorker.perform(job) == :ok
    assert unfilled(s) in [1, 4]
    assert %{failure: 0, discard: 0} = Oban.drain_queue(queue: :backfill, with_recursion: true)
    assert unfilled(s) == 0
    assert BackfillWorker.perform(job) == :ok
    assert Enum.map(ids, &row/1) == for(i <- 1..7, do: [i, i, "EUR"])
    assert unfilled(other) == 1
    assert Repo.query!("select distinct updated_at from orders").rows |> length() == 1
  end

  test "backfill chain drains and filled rows are not touched", %{s: s} do
    keep = legacy_insert(s, 5)
    ids = for i <- 1..10, do: legacy_insert(s, i)
    unfill(ids)
    set_currency(s, "CHF")
    {:ok, _} = Backfill.enqueue(s.org_id, 4)
    assert %{failure: 0, discard: 0} = Oban.drain_queue(queue: :backfill, with_recursion: true)
    assert unfilled(s) == 0
    assert row(keep) == [5, 5, "EUR"]
    assert row(hd(ids)) == [1, 1, "CHF"]
    assert all_enqueued(worker: BackfillWorker) == []
  end

  test "page shows the currency, also before backfill", %{s: s} do
    a = legacy_insert(s, 1250)
    b = legacy_insert(s, 990)
    unfill([b])
    {:ok, view, _} = live(log_in(s), "/orders")
    assert render(element(view, "#orders-#{a}")) =~ "12.50 EUR"
    assert render(element(view, "#orders-#{b}")) =~ "9.90 EUR"
  end
end
