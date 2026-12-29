defmodule Shop.Scope do
  @moduledoc """
  The caller of a context function. Every read and write is limited to `org_id`.
  A record belonging to another organization is reported as `{:error, :not_found}`,
  never as a permission error, so ids cannot be probed.

  Roles: `:admin` and `:member`. A member may only change their own orders.
  """
  @enforce_keys [:org_id, :user_id, :role]
  defstruct [:org_id, :user_id, :role]

  def for_user(%Shop.Accounts.User{} = user) do
    %__MODULE__{org_id: user.org_id, user_id: user.id, role: String.to_existing_atom(user.role)}
  end

  def admin?(%__MODULE__{role: role}), do: role == :admin

  def can_manage?(%__MODULE__{} = scope, %{user_id: owner_id}),
    do: admin?(scope) or scope.user_id == owner_id
end
