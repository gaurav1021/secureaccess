# Consistency: revocation committed while a reader checks in one transaction

allow_after_commit: checks that STARTED after the revoke committed and still returned ALLOW.
READ COMMITTED takes a snapshot per statement; REPEATABLE READ keeps the transaction's first snapshot.

| scale | shape | strategy | isolation | checks | started_after_commit | allow_after_commit | first_deny_after_commit_ms | new_transaction_result | not_ok |
|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | rebac_cte | read committed | 748 | 518 | 0 | 0.351 | False | 0 |
| S | shallow_wide | rebac_cte | repeatable read | 755 | 523 | 523 |  | False | 0 |
| S | shallow_wide | rebac_closure | read committed | 12443 | 8244 | 0 | 0.048 | False | 0 |
| S | shallow_wide | rebac_closure | repeatable read | 10575 | 6875 | 6875 |  | False | 0 |
| S | shallow_wide | rbac | read committed | 9663 | 6574 | 0 | 0.058 | False | 0 |
| S | shallow_wide | rbac | repeatable read | 9411 | 6145 | 6145 |  | False | 0 |
| S | deep_narrow | rebac_cte | read committed | 339 | 226 | 0 | 1.825 | False | 0 |
| S | deep_narrow | rebac_cte | repeatable read | 343 | 230 | 230 |  | False | 0 |
| S | deep_narrow | rebac_closure | read committed | 11098 | 7239 | 0 | 0.042 | False | 0 |
| S | deep_narrow | rebac_closure | repeatable read | 9484 | 6844 | 6844 |  | False | 0 |
| S | deep_narrow | rbac | read committed | 8804 | 6021 | 0 | 0.054 | False | 0 |
| S | deep_narrow | rbac | repeatable read | 10202 | 6650 | 6650 |  | False | 0 |
| S | cyclic | rebac_cte | read committed | 156 | 104 | 0 | 0.322 | False | 0 |
| S | cyclic | rebac_cte | repeatable read | 157 | 104 | 104 |  | False | 0 |
| S | cyclic | rebac_closure | read committed | 12021 | 8062 | 0 | 0.059 | False | 0 |
| S | cyclic | rebac_closure | repeatable read | 11424 | 7840 | 7840 |  | False | 0 |
| S | cyclic | rbac | read committed | 10848 | 7036 | 0 | 0.089 | False | 0 |
| S | cyclic | rbac | repeatable read | 10989 | 7041 | 7041 |  | False | 0 |
| S | diamond_heavy | rebac_cte | read committed | 545 | 366 | 0 | 0.080 | False | 0 |
| S | diamond_heavy | rebac_cte | repeatable read | 542 | 382 | 382 |  | False | 0 |
| S | diamond_heavy | rebac_closure | read committed | 12181 | 7979 | 0 | 0.073 | False | 0 |
| S | diamond_heavy | rebac_closure | repeatable read | 11694 | 7723 | 7723 |  | False | 0 |
| S | diamond_heavy | rbac | read committed | 8218 | 5495 | 0 | 0.075 | False | 0 |
| S | diamond_heavy | rbac | repeatable read | 9644 | 6627 | 6627 |  | False | 0 |
