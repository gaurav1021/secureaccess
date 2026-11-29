# Summary: consistency experiment per strategy and isolation level

Over all configurations where the experiment ran. allow_after_commit: checks that started after the revoke committed and still returned ALLOW. new_transaction_allow: checks in a new transaction after the reader's transaction that returned ALLOW (expected 0).

| strategy | isolation | configurations | checks_started_after_commit | allow_after_commit | max_first_deny_after_commit_ms | new_transaction_allow | not_ok |
|---|---|---|---|---|---|---|---|
| rebac_cte | read committed | 15 | 14,297 | 0 | 4.866 | 0 | 0 |
| rebac_cte | repeatable read | 15 | 14,490 | 14,490 |  | 0 | 0 |
| rebac_closure | read committed | 12 | 61,005 | 0 | 0.199 | 0 | 0 |
| rebac_closure | repeatable read | 12 | 58,144 | 58,144 |  | 0 | 0 |
| rbac | read committed | 14 | 70,105 | 0 | 0.169 | 0 | 0 |
| rbac | repeatable read | 14 | 62,108 | 62,108 |  | 0 | 0 |
