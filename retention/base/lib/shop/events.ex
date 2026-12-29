defmodule Shop.Events do
  @moduledoc """
  PubSub events. One topic per organization and resource.

  Events are published only after the database transaction that caused them has
  committed, and only when something actually changed (a repeated or rejected
  operation publishes nothing).

  Order events: `{:order_created, order}`, `{:order_updated, order}`.
  Product events: `{:product_updated, product}`.
  """
  def topic(org_id, resource), do: "org:#{org_id}:#{resource}"

  def subscribe(org_id, resource),
    do: Phoenix.PubSub.subscribe(Shop.PubSub, topic(org_id, resource))

  def publish(org_id, resource, event),
    do: Phoenix.PubSub.broadcast(Shop.PubSub, topic(org_id, resource), event)
end
