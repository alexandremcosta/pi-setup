defmodule Shop.DataCase do
  @moduledoc "Each test starts from empty tables. Tests use real connections, so concurrency is real."
  use ExUnit.CaseTemplate

  using do
    quote do
      use Oban.Testing, repo: Shop.Repo
      import Ecto.Query
      import Shop.Fixtures
      alias Shop.Repo
    end
  end

  setup do
    %{rows: rows} =
      Shop.Repo.query!(
        "select tablename from pg_tables where schemaname = 'public' and tablename <> 'schema_migrations'"
      )

    tables = Enum.map_join(rows, ",", fn [t] -> ~s("#{t}") end)
    Shop.Repo.query!("TRUNCATE #{tables} RESTART IDENTITY CASCADE")
    :ok
  end
end
