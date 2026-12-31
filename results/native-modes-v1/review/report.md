The change introduces an off-by-one error that permits jobs to be admitted when the quota is already exhausted, including when the limit is zero.

Review comment:

- [P1] Reject jobs when the quota is already full — /private/tmp/tmpw79jpq9x/quota.ex:3-3
  When `used == limit`, the new `<=` comparison admits another job even though no capacity remains. For example, `Quota.admit?(5, 5)` now returns `true`, allowing usage to exceed the limit by one. Restore the strict `<` comparison to enforce the documented admission rule.