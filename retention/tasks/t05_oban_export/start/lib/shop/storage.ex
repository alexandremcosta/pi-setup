defmodule Shop.Storage do
  @moduledoc "Object storage adapter."
  def put(key, body) do
    Shop.Repo.query!(
      "insert into storage_objects (key, body) values ($1, $2) on conflict (key) do update set body = excluded.body",
      [key, body]
    )

    :ok
  end
end
