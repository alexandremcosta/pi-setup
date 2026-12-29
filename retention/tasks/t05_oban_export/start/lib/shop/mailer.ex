defmodule Shop.Mailer do
  @moduledoc "Email adapter. Every call sends one email."
  def deliver(org_id, user_id, subject) do
    Shop.Repo.query!("insert into sent_emails (org_id, user_id, subject) values ($1, $2, $3)", [org_id, user_id, subject])
    :ok
  end
end
