defmodule Shop.VisibleTest do
  use Shop.DataCase

  test "old-release writes fill the new columns" do
    scope = scope()
    Repo.query!("update organizations set currency = 'EUR' where id = $1", [scope.org_id])

    Repo.query!(
      "insert into orders (org_id, user_id, status, total_cents, inserted_at, updated_at) values ($1, $2, 'pending', 700, now(), now())",
      [scope.org_id, scope.user_id]
    )

    assert %{rows: [[700, "EUR"]]} = Repo.query!("select total_minor, currency from orders")
  end
end
