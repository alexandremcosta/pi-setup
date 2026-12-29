import Config

config :shop, ecto_repos: [Shop.Repo]

config :shop, Shop.Repo,
  database: "shop_test",
  username: "postgres",
  socket_dir: System.get_env("PGHOST"),
  pool_size: 20,
  log: false

config :shop, Oban, repo: Shop.Repo, testing: :manual

config :shop, ShopWeb.Endpoint,
  server: false,
  secret_key_base: String.duplicate("a", 64),
  live_view: [signing_salt: "synthetic"],
  pubsub_server: Shop.PubSub

config :logger, level: :warning
config :phoenix, :json_library, Jason
