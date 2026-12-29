Store-credit transfers overdraw wallets and double-spend on client retries. Fix `Shop.Wallets.transfer(scope, from_wallet_id, to_wallet_id, amount_cents, key)`.

Requirements, checked in this order
1. A request whose `key` was already used by a successful transfer of this organization returns `{:ok, that_transfer}` if both wallet ids and the amount are the same (even if funds are now insufficient), else `{:error, :key_conflict}`.
2. `amount_cents` is a positive integer, else `{:error, :invalid_amount}`. Source and destination differ, else `{:error, :same_account}`.
3. Both wallets belong to the caller's organization, else `{:error, :not_found}`.
4. A member may only transfer out of their own wallet, else `{:error, :forbidden}`. Admins may transfer out of any wallet of the organization.
5. The source balance covers the amount, else `{:error, :insufficient_funds}`.
- A successful transfer moves the money atomically and returns `{:ok, transfer}`. A failed request leaves no trace and its key can be used again.
- Under concurrency balances never go negative, money is never created or lost, the same key is applied at most once (all callers get the same transfer), and opposite-direction transfers never deadlock.
- It is a user state change (action "wallet.transferred", subject "transfer"), and publishes `{:wallet_transferred, transfer}` on the organization's `:wallets` events. Follow the project's conventions for both.
