defmodule Shop.HiddenTest do
  use Shop.DataCase
  alias Shop.{Events, Wallets}
  alias Shop.Wallets.{Transfer, Wallet}

  setup do
    s = scope()
    organization = Repo.get!(Shop.Accounts.Organization, s.org_id)
    peer = scope(organization)
    admin = scope(organization, "admin")
    a = wallet(s, 100)
    b = wallet(peer, 100)
    %{s: s, peer: peer, admin: admin, a: a, b: b}
  end

  defp wallet(s, n), do: Repo.insert!(%Wallet{org_id: s.org_id, user_id: s.user_id, balance_cents: n})
  defp bal(w), do: Repo.get!(Wallet, w.id).balance_cents
  defp count, do: Repo.aggregate(Transfer, :count)

  test "validation, order and no trace", %{s: s, peer: peer, admin: admin, a: a, b: b} do
    assert Wallets.transfer(s, a.id, b.id, 0, "k") == {:error, :invalid_amount}
    assert Wallets.transfer(s, a.id, b.id, -5, "k") == {:error, :invalid_amount}
    assert Wallets.transfer(s, a.id, a.id, 5, "k") == {:error, :same_account}
    other = scope(org("Other"), "admin")
    f = wallet(other, 100)
    assert Wallets.transfer(s, a.id, f.id, 5, "k") == {:error, :not_found}
    assert Wallets.transfer(other, a.id, f.id, 5, "k") == {:error, :not_found}
    assert Wallets.transfer(s, a.id, 999_999, 5, "k") == {:error, :not_found}
    assert Wallets.transfer(peer, a.id, b.id, 5, "k") == {:error, :forbidden}
    assert Wallets.transfer(s, a.id, b.id, 101, "k") == {:error, :insufficient_funds}
    assert {count(), bal(a), bal(b), Shop.Audit.list(s)} == {0, 100, 100, []}
    assert {:ok, _} = Wallets.transfer(admin, a.id, b.id, 100, "k")
    assert {bal(a), bal(b)} == {0, 200}
  end

  test "replay and conflict", %{s: s, a: a, b: b} do
    Events.subscribe(s.org_id, :wallets)
    {:ok, t} = Wallets.transfer(s, a.id, b.id, 100, "k")
    assert_receive {:wallet_transferred, %{id: id}}
    assert id == t.id
    assert {:ok, %{id: ^id}} = Wallets.transfer(s, a.id, b.id, 100, "k")
    assert Wallets.transfer(s, a.id, b.id, 99, "k") == {:error, :key_conflict}
    assert Wallets.transfer(s, b.id, a.id, 100, "k") == {:error, :key_conflict}
    refute_receive {:wallet_transferred, _}, 100
    assert [%{action: "wallet.transferred", subject_type: "transfer", subject_id: ^id}] = Shop.Audit.list(s)
    other = scope(org("Other"))
    x = wallet(other, 10)
    y = wallet(other, 0)
    assert {:ok, t2} = Wallets.transfer(other, x.id, y.id, 1, "k")
    assert t2.id != id
  end

  test "same key concurrently", %{s: s, a: a, b: b} do
    for n <- 1..5 do
      ids =
        1..10
        |> Task.async_stream(fn _ -> Wallets.transfer(s, a.id, b.id, 2, "c#{n}") end, max_concurrency: 10)
        |> Enum.map(fn {:ok, {:ok, t}} -> t.id end)

      assert length(Enum.uniq(ids)) == 1
      assert {count(), bal(a)} == {n, 100 - 2 * n}
    end
  end

  test "opposite directions and overdraft", %{s: s, admin: admin, a: a, b: b} do
    results =
      1..80
      |> Task.async_stream(
        fn i ->
          {x, y} = if rem(i, 2) == 0, do: {a, b}, else: {b, a}
          Wallets.transfer(admin, x.id, y.id, 37, "k#{i}")
        end, max_concurrency: 16, timeout: 20_000)
      |> Enum.map(fn {:ok, r} -> r end)

    assert Enum.all?(results, &(match?({:ok, _}, &1) or &1 == {:error, :insufficient_funds}))
    assert bal(a) >= 0 and bal(b) >= 0
    assert bal(a) + bal(b) == 200
    assert count() == Enum.count(results, &match?({:ok, _}, &1))
    c = wallet(s, 10)

    drained =
      1..20
      |> Task.async_stream(fn i -> Wallets.transfer(s, c.id, b.id, 3, "d#{i}") end, max_concurrency: 16)
      |> Enum.count(&match?({:ok, {:ok, _}}, &1))

    assert {drained, bal(c)} == {3, 1}
  end
end
