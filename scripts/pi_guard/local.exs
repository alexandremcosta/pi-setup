import Config
app = Mix.Project.config()[:app]
for repo <- Application.get_env(app, :ecto_repos, []) do
  opts = Application.get_env(app, repo, [])
  config app, repo, Keyword.merge(Keyword.drop(opts, [:url, :socket, :hostname, :endpoints, :password]),
    socket_dir: System.fetch_env!("PGHOST"), port: 55439, username: "app")
end
for {name, opts} <- Application.get_all_env(app),
    is_atom(name), String.ends_with?(Atom.to_string(name), ".Endpoint"),
    is_list(opts), is_list(opts[:http]) do
  http = Keyword.merge(opts[:http], ip: {127,0,0,1}, port: String.to_integer(System.fetch_env!("PORT")))
  config app, name, Keyword.put(opts, :http, http)
end
