defmodule Shop.VisibleTest do
  use Shop.DataCase
  alias Shop.{Wallets, Wallets.Wallet}

  test "a retried request moves money once" do
    scope = scope()
    other = user(Repo.get!(Shop.Accounts.Organization, scope.org_id))
    a = Repo.insert!(%Wallet{org_id: scope.org_id, user_id: scope.user_id, balance_cents: 100})
    b = Repo.insert!(%Wallet{org_id: scope.org_id, user_id: other.id})
    {:ok, t1} = Wallets.transfer(scope, a.id, b.id, 60, "k1")
    assert {:ok, %{id: id}} = Wallets.transfer(scope, a.id, b.id, 60, "k1")
    assert id == t1.id
    assert Repo.get!(Wallet, a.id).balance_cents == 40
  end
end
