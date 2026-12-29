defmodule Shop.MixProject do
  use Mix.Project

  def project do
    [app: :shop, version: "0.1.0", elixir: "~> 1.19", elixirc_paths: paths(Mix.env()), deps: deps()]
  end

  def application, do: [mod: {Shop.Application, []}, extra_applications: [:logger]]

  defp paths(:test), do: ["lib", "test/support"]
  defp paths(_), do: ["lib"]

  defp deps do
    [
      {:phoenix, "~> 1.8"},
      {:phoenix_live_view, "~> 1.2"},
      {:phoenix_html, "~> 4.0"},
      {:ecto_sql, "~> 3.14"},
      {:postgrex, "~> 0.22"},
      {:oban, "~> 2.0"},
      {:jason, "~> 1.4"},
      {:lazy_html, "~> 0.1", only: :test}
    ]
  end
end
