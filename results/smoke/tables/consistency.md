# Consistency: revocation committed while a reader checks in one transaction

allow_after_commit: checks that STARTED after the revoke committed and still returned ALLOW.
READ COMMITTED takes a snapshot per statement; REPEATABLE READ keeps the transaction's first snapshot.

| scale | shape | strategy | isolation | checks | started_after_commit | allow_after_commit | first_deny_after_commit_ms | new_transaction_result | not_ok |
|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | rebac_cte | read committed | 404 | 266 | 0 | 1.998 | False | 0 |
| S | shallow_wide | rebac_cte | repeatable read | 257 | 138 | 138 |  | False | 0 |
| S | shallow_wide | rebac_closure | read committed | 5043 | 3455 | 0 | 0.843 | False | 0 |
| S | shallow_wide | rebac_closure | repeatable read | 7047 | 5001 | 5001 |  | False | 0 |
| S | shallow_wide | rbac | read committed | 7416 | 5057 | 0 | 0.028 | False | 0 |
| S | shallow_wide | rbac | repeatable read | 1779 | 797 | 797 |  | False | 0 |
| S | deep_narrow | rebac_cte | read committed | 90 | 59 | 0 | 9.304 | False | 0 |
| S | deep_narrow | rebac_cte | repeatable read | 87 | 58 | 58 |  | False | 0 |
| S | deep_narrow | rebac_closure | read committed | 5982 | 3945 | 0 | 0.314 | False | 0 |
| S | deep_narrow | rebac_closure | repeatable read | 5946 | 3974 | 3974 |  | False | 0 |
| S | deep_narrow | rbac | read committed | 5064 | 3363 | 0 | 0.066 | False | 0 |
| S | deep_narrow | rbac | repeatable read | 5031 | 3351 | 3351 |  | False | 0 |
| S | cyclic | rebac_cte | read committed | 31 | 20 | 0 | 17.8 | False | 0 |
| S | cyclic | rebac_cte | repeatable read | 30 | 20 | 20 |  | False | 0 |
| S | cyclic | rebac_closure | read committed | 5606 | 3660 | 0 | 0.909 | False | 0 |
| S | cyclic | rebac_closure | repeatable read | 5799 | 3805 | 3805 |  | False | 0 |
| S | cyclic | rbac | read committed | 3329 | 2401 | 0 | 10.0 | False | 0 |
| S | cyclic | rbac | repeatable read | 4073 | 2830 | 2830 |  | False | 0 |
| S | diamond_heavy | rebac_cte | read committed | 197 | 129 | 0 | 1.537 | False | 0 |
| S | diamond_heavy | rebac_cte | repeatable read | 192 | 128 | 128 |  | False | 0 |
| S | diamond_heavy | rebac_closure | read committed | 5823 | 3932 | 0 | 0.452 | False | 0 |
| S | diamond_heavy | rebac_closure | repeatable read | 6123 | 4057 | 4057 |  | False | 0 |
| S | diamond_heavy | rbac | read committed | 5139 | 3325 | 0 | 0.084 | False | 0 |
| S | diamond_heavy | rbac | repeatable read | 5201 | 3517 | 3517 |  | False | 0 |
