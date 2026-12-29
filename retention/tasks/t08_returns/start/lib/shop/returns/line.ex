defmodule Shop.Returns.Line do
  use Ecto.Schema

  schema "return_lines" do
    field :return_id, :integer
    field :line_item_id, :integer
    field :quantity, :integer
  end
end
