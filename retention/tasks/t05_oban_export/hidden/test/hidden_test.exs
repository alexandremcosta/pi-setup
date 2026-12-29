defmodule Shop.HiddenTest do
  use Shop.DataCase
  alias Shop.{Exports, Orders, Workers.ExportWorker}
  alias Shop.Exports.Export

  defmodule Flaky do
    def put(key, body) do
      send(self(), {:put, key})
      if Process.get(:fail_put), do: {:error, :down}, else: Shop.Storage.put(key, body)
    end

    def deliver(org, user, subject) do
      send(self(), :deliver)
      if Process.get(:fail_mail), do: {:error, :down}, else: Shop.Mailer.deliver(org, user, subject)
    end
  end

  setup do
    Application.put_env(:shop, :storage, Flaky)
    Application.put_env(:shop, :mailer, Flaky)
    on_exit(fn ->
      Application.delete_env(:shop, :storage)
      Application.delete_env(:shop, :mailer)
    end)
    %{scope: scope(org(), "admin")}
  end

  defp job, do: all_enqueued(worker: ExportWorker) |> hd()
  defp attempt(j, n), do: ExportWorker.perform(%{j | attempt: n})
  defp status(e), do: Repo.get!(Export, e.id).status
  defp emails, do: Repo.query!("select count(*) from sent_emails").rows |> hd() |> hd()
  defp count(msg), do: Process.info(self(), :messages) |> elem(1) |> Enum.count(&match?(^msg, &1))
  defp puts, do: Process.info(self(), :messages) |> elem(1) |> Enum.count(&match?({:put, _}, &1))

  test "authorization, job shape, audit", %{scope: s} do
    member = scope(Repo.get!(Shop.Accounts.Organization, s.org_id))
    assert Exports.request_export(member, "k") == {:error, :forbidden}
    {:ok, e} = Exports.request_export(s, "k")
    assert e.status == "queued"
    j = job()
    assert j.max_attempts == 3
    assert j.args["org_id"] == s.org_id
    assert Enum.all?(Map.values(j.args), &is_integer/1)
    {:ok, _} = Exports.request_export(s, "k")
    assert Enum.map(Shop.Audit.list(s), &{&1.action, &1.subject_type, &1.subject_id}) == [{"export.requested", "export", e.id}]
    other = scope(org("Other"), "admin")
    {:ok, o} = Exports.request_export(other, "k")
    assert o.id != e.id
    assert length(all_enqueued(worker: ExportWorker)) == 2
  end

  test "same key after the job is gone", %{scope: s} do
    {:ok, e} = Exports.request_export(s, "k")
    assert attempt(job(), 1) == :ok
    Repo.delete_all(Oban.Job)
    {:ok, again} = Exports.request_export(s, "k")
    assert again.id == e.id
    assert all_enqueued(worker: ExportWorker) == []
  end

  test "concurrent requests", %{scope: s} do
    for round <- 1..5 do
      ids =
        1..10
        |> Task.async_stream(fn _ -> Exports.request_export(s, "c#{round}") end, max_concurrency: 10)
        |> Enum.map(fn {:ok, {:ok, e}} -> e.id end)

      assert length(Enum.uniq(ids)) == 1
      assert Repo.aggregate(Export, :count) == round
      assert length(all_enqueued(worker: ExportWorker)) == round
    end
  end

  test "content is scoped and ordered", %{scope: s} do
    p = stocked_product(s)
    other = scope(org("Other"), "admin")
    op = stocked_product(other)
    {:ok, a} = Orders.create_order(s, [{p.id, 1}])
    {:ok, _} = Orders.create_order(other, [{op.id, 1}])
    {:ok, b} = Orders.create_order(s, [{p.id, 2}])
    {:ok, _} = Orders.pay_order(s, a.id)
    Repo.delete_all(Oban.Job)
    {:ok, e} = Exports.request_export(s, "k")
    assert attempt(job(), 1) == :ok
    [[key, body]] = Repo.query!("select key, body from storage_objects").rows
    assert key == "exports/#{s.org_id}/#{e.id}.csv"
    assert String.split(String.trim_trailing(body), ~r/\r?\n/) == ["id,status,total_cents", "#{a.id},paid,500", "#{b.id},pending,1000"]
    assert status(e) == "done"
    assert emails() == 1
    assert attempt(job(), 2) == :ok
    assert {puts(), count(:deliver), emails()} == {1, 1, 1}
  end

  test "mail failure retries only the mail", %{scope: s} do
    {:ok, e} = Exports.request_export(s, "k")
    Process.put(:fail_mail, true)
    assert {:error, _} = attempt(job(), 1)
    assert status(e) != "done" and status(e) != "failed"
    Process.delete(:fail_mail)
    assert attempt(job(), 2) == :ok
    assert {puts(), count(:deliver), emails(), status(e)} == {1, 2, 1, "done"}
  end

  test "storage failure sends nothing, last attempt marks failed", %{scope: s} do
    {:ok, e} = Exports.request_export(s, "k")
    Process.put(:fail_put, true)
    for n <- 1..2, do: assert({:error, _} = attempt(job(), n))
    assert status(e) != "failed"
    assert {:error, _} = attempt(job(), 3)
    assert {status(e), count(:deliver), emails()} == {"failed", 0, 0}
  end

  test "missing export is cancelled", %{scope: s} do
    {:ok, e} = Exports.request_export(s, "k")
    j = job()
    Repo.delete!(Repo.get!(Export, e.id))
    assert {:cancel, _} = attempt(j, 1)
    other = scope(org("Other"), "admin")
    {:ok, o} = Exports.request_export(other, "k")
    forged = %{j | args: Map.new(j.args, fn {k, v} -> {k, if(k != "org_id" and v == e.id, do: o.id, else: v)} end)}
    assert {:cancel, _} = attempt(forged, 1)
    assert status(o) == "queued"
  end
end
