# Correctness evidence

compared: completed checks whose answer was compared with the oracle's label (mixed phase: the label for the state the check ran on, including a pending write).
mismatches: compared checks whose answer differed from the oracle's.
not_compared: checks that returned no answer, by status (depth_limit = Strategy A's documented max-depth error; the result is indeterminate, not wrong).
full_state_verification: diff() of the stored derived state against a full recomputation, after all phases; skipped where the build took longer than the profile's verify_max_build_s.

| scale | shape | strategy | run_reads | compared_reads | mismatches_reads | not_compared_reads | run_mixed | compared_mixed | mismatches_mixed | not_compared_mixed | full_state_verification |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | rebac_cte | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | n/a (no derived state) |
| S | shallow_wide | rebac_closure | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| S | shallow_wide | rbac | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| S | deep_narrow | rebac_cte | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | n/a (no derived state) |
| S | deep_narrow | rebac_closure | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| S | deep_narrow | rbac | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| S | cyclic | rebac_cte | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | n/a (no derived state) |
| S | cyclic | rebac_closure | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| S | cyclic | rbac | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| S | diamond_heavy | rebac_cte | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | n/a (no derived state) |
| S | diamond_heavy | rebac_closure | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| S | diamond_heavy | rbac | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| M | shallow_wide | rebac_cte | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | n/a (no derived state) |
| M | shallow_wide | rebac_closure | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| M | shallow_wide | rbac | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| M | deep_narrow | rebac_cte | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | n/a (no derived state) |
| M | deep_narrow | rebac_closure | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| M | deep_narrow | rbac | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| M | cyclic | rebac_cte | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | n/a (no derived state) |
| M | cyclic | rebac_closure | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| M | cyclic | rbac | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| M | diamond_heavy | rebac_cte | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | n/a (no derived state) |
| M | diamond_heavy | rebac_closure | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| M | diamond_heavy | rbac | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| L | shallow_wide | rebac_cte | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | n/a (no derived state) |
| L | shallow_wide | rebac_closure | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| L | shallow_wide | rbac | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| L | deep_narrow | rebac_cte | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | n/a (no derived state) |
| L | deep_narrow | rebac_closure | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | skipped (build took 1833 s > 1800 s; diff() costs about a rebuild) |
| L | deep_narrow | rbac | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| L | cyclic | rebac_cte | 15,000 | 15,000 | 0 |  | 2,492 | 2,492 | 0 |  | n/a (no derived state) |
| L | cyclic | rbac | 15,000 | 15,000 | 0 |  | 3,983 | 3,983 | 0 |  | not run (configuration stopped) |
| L | diamond_heavy | rebac_cte | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | n/a (no derived state) |
| L | diamond_heavy | rebac_closure | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | skipped (build took 2008 s > 1800 s; diff() costs about a rebuild) |
| L | diamond_heavy | rbac | 15,000 | 15,000 | 0 |  | 6,804 | 6,804 | 0 |  | ok |
| XL | shallow_wide | rebac_cte | 3,000 | 3,000 | 0 |  | 3,406 | 3,406 | 0 |  | n/a (no derived state) |
| XL | shallow_wide | rebac_closure | 3,000 | 3,000 | 0 |  | 3,406 | 3,406 | 0 |  | skipped (build took 2167 s > 1800 s; diff() costs about a rebuild) |
| XL | shallow_wide | rbac | 3,000 | 3,000 | 0 |  | 3,406 | 3,406 | 0 |  | ok |
| XL | deep_narrow | rebac_cte | 3,000 | 3,000 | 0 |  | 3,406 | 3,406 | 0 |  | n/a (no derived state) |
| XL | deep_narrow | rbac | 3,000 | 3,000 | 0 |  | 3,406 | 3,406 | 0 |  | ok |
| XL | cyclic | rebac_cte | 3,000 | 2,145 | 0 | depth_limit=855 | 3,406 | 2,426 | 0 | depth_limit=980 | n/a (no derived state) |
| XL | diamond_heavy | rebac_cte | 3,000 | 3,000 | 0 |  | 3,406 | 3,406 | 0 |  | n/a (no derived state) |
| XL | diamond_heavy | rbac | 3,000 | 3,000 | 0 |  | 3,406 | 3,406 | 0 |  | ok |
| L | cyclic | rebac_closure |  |  |  |  |  |  |  |  | not built: build exceeded 1800 s |
| XL | cyclic | rebac_closure |  |  |  |  |  |  |  |  | not built: build exceeded 1800 s |
| XL | cyclic | rbac |  |  |  |  |  |  |  |  | not built: build exceeded 1800 s |
| XL | deep_narrow | rebac_closure |  |  |  |  |  |  |  |  | not built: build exceeded 1800 s |
| XL | diamond_heavy | rebac_closure |  |  |  |  |  |  |  |  | not built: build exceeded 1800 s |
