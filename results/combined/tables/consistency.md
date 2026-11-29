# Consistency: revocation committed while a reader checks in one transaction

allow_after_commit: checks that STARTED after the revoke committed and still returned ALLOW.
READ COMMITTED takes a snapshot per statement; REPEATABLE READ keeps the transaction's first snapshot.

| scale | shape | strategy | isolation | checks | started_after_commit | allow_after_commit | first_deny_after_commit_ms | new_transaction_result | not_ok |
|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | rebac_cte | read committed | 595 | 412 | 0 | 0.391 | False | 0 |
| S | shallow_wide | rebac_cte | repeatable read | 621 | 426 | 426 |  | False | 0 |
| S | shallow_wide | rebac_closure | read committed | 8,232 | 5,460 | 0 | 0.048 | False | 0 |
| S | shallow_wide | rebac_closure | repeatable read | 7,172 | 4,795 | 4,795 |  | False | 0 |
| S | shallow_wide | rbac | read committed | 7,772 | 5,190 | 0 | 0.105 | False | 0 |
| S | shallow_wide | rbac | repeatable read | 7,157 | 4,561 | 4,561 |  | False | 0 |
| S | deep_narrow | rebac_cte | read committed | 295 | 195 | 0 | 1.493 | False | 0 |
| S | deep_narrow | rebac_cte | repeatable read | 289 | 196 | 196 |  | False | 0 |
| S | deep_narrow | rebac_closure | read committed | 6,367 | 4,564 | 0 | 0.108 | False | 0 |
| S | deep_narrow | rebac_closure | repeatable read | 7,630 | 5,041 | 5,041 |  | False | 0 |
| S | deep_narrow | rbac | read committed | 7,057 | 4,794 | 0 | 0.038 | False | 0 |
| S | deep_narrow | rbac | repeatable read | 6,920 | 4,429 | 4,429 |  | False | 0 |
| S | cyclic | rebac_cte | read committed | 124 | 83 | 0 | 4.866 | False | 0 |
| S | cyclic | rebac_cte | repeatable read | 131 | 85 | 85 |  | False | 0 |
| S | cyclic | rebac_closure | read committed | 6,623 | 4,663 | 0 | 0.056 | False | 0 |
| S | cyclic | rebac_closure | repeatable read | 7,072 | 4,540 | 4,540 |  | False | 0 |
| S | cyclic | rbac | read committed | 6,464 | 3,820 | 0 | 0.085 | False | 0 |
| S | cyclic | rbac | repeatable read | 6,413 | 3,889 | 3,889 |  | False | 0 |
| S | diamond_heavy | rebac_cte | read committed | 471 | 321 | 0 | 1.381 | False | 0 |
| S | diamond_heavy | rebac_cte | repeatable read | 484 | 331 | 331 |  | False | 0 |
| S | diamond_heavy | rebac_closure | read committed | 6,542 | 4,377 | 0 | 0.062 | False | 0 |
| S | diamond_heavy | rebac_closure | repeatable read | 5,600 | 4,291 | 4,291 |  | False | 0 |
| S | diamond_heavy | rbac | read committed | 6,515 | 4,219 | 0 | 0.043 | False | 0 |
| S | diamond_heavy | rbac | repeatable read | 4,033 | 2,203 | 2,203 |  | False | 0 |
| M | shallow_wide | rebac_cte | read committed | 439 | 286 | 0 | 0.106 | False | 0 |
| M | shallow_wide | rebac_cte | repeatable read | 461 | 307 | 307 |  | False | 0 |
| M | shallow_wide | rebac_closure | read committed | 7,547 | 5,194 | 0 | 0.199 | False | 0 |
| M | shallow_wide | rebac_closure | repeatable read | 7,168 | 4,582 | 4,582 |  | False | 0 |
| M | shallow_wide | rbac | read committed | 7,310 | 4,899 | 0 | 0.075 | False | 0 |
| M | shallow_wide | rbac | repeatable read | 7,435 | 5,012 | 5,012 |  | False | 0 |
| M | deep_narrow | rebac_cte | read committed | 399 | 266 | 0 | 1.760 | False | 0 |
| M | deep_narrow | rebac_cte | repeatable read | 409 | 274 | 274 |  | False | 0 |
| M | deep_narrow | rebac_closure | read committed | 7,924 | 5,244 | 0 | 0.198 | False | 0 |
| M | deep_narrow | rebac_closure | repeatable read | 5,264 | 3,337 | 3,337 |  | False | 0 |
| M | deep_narrow | rbac | read committed | 6,955 | 4,752 | 0 | 0.044 | False | 0 |
| M | deep_narrow | rbac | repeatable read | 5,603 | 4,455 | 4,455 |  | False | 0 |
| M | cyclic | rebac_cte | read committed | 2,787 | 1,873 | 0 | 0.220 | False | 0 |
| M | cyclic | rebac_cte | repeatable read | 2,628 | 1,769 | 1,769 |  | False | 0 |
| M | cyclic | rebac_closure | read committed | 8,147 | 5,538 | 0 | 0.036 | False | 0 |
| M | cyclic | rebac_closure | repeatable read | 7,834 | 5,202 | 5,202 |  | False | 0 |
| M | cyclic | rbac | read committed | 8,450 | 5,555 | 0 | 0.042 | False | 0 |
| M | cyclic | rbac | repeatable read | 6,776 | 4,172 | 4,172 |  | False | 0 |
| M | diamond_heavy | rebac_cte | read committed | 507 | 338 | 0 | 0.986 | False | 0 |
| M | diamond_heavy | rebac_cte | repeatable read | 511 | 346 | 346 |  | False | 0 |
| M | diamond_heavy | rebac_closure | read committed | 7,617 | 4,823 | 0 | 0.062 | False | 0 |
| M | diamond_heavy | rebac_closure | repeatable read | 8,062 | 5,483 | 5,483 |  | False | 0 |
| M | diamond_heavy | rbac | read committed | 6,984 | 4,576 | 0 | 0.049 | False | 0 |
| M | diamond_heavy | rbac | repeatable read | 7,184 | 4,815 | 4,815 |  | False | 0 |
| L | shallow_wide | rebac_cte | read committed | 3,333 | 2,316 | 0 | 0.206 | False | 0 |
| L | shallow_wide | rebac_cte | repeatable read | 3,204 | 2,167 | 2,167 |  | False | 0 |
| L | shallow_wide | rebac_closure | read committed | 6,987 | 4,526 | 0 | 0.038 | False | 0 |
| L | shallow_wide | rebac_closure | repeatable read | 7,699 | 5,214 | 5,214 |  | False | 0 |
| L | shallow_wide | rbac | read committed | 7,751 | 5,052 | 0 | 0.039 | False | 0 |
| L | shallow_wide | rbac | repeatable read | 8,022 | 5,375 | 5,375 |  | False | 0 |
| L | deep_narrow | rebac_cte | read committed | 467 | 307 | 0 | 0.177 | False | 0 |
| L | deep_narrow | rebac_cte | repeatable read | 513 | 345 | 345 |  | False | 0 |
| L | deep_narrow | rebac_closure | read committed | 7,738 | 5,481 | 0 | 0.074 | False | 0 |
| L | deep_narrow | rebac_closure | repeatable read | 6,701 | 4,610 | 4,610 |  | False | 0 |
| L | deep_narrow | rbac | read committed | 6,932 | 4,791 | 0 | 0.087 | False | 0 |
| L | deep_narrow | rbac | repeatable read | 6,833 | 4,543 | 4,543 |  | False | 0 |
| L | diamond_heavy | rebac_cte | read committed | 1,138 | 776 | 0 | 0.063 | False | 0 |
| L | diamond_heavy | rebac_cte | repeatable read | 1,189 | 834 | 834 |  | False | 0 |
| L | diamond_heavy | rebac_closure | read committed | 8,088 | 5,501 | 0 | 0.063 | False | 0 |
| L | diamond_heavy | rebac_closure | repeatable read | 7,958 | 5,543 | 5,543 |  | False | 0 |
| L | diamond_heavy | rbac | read committed | 7,560 | 5,193 | 0 | 0.169 | False | 0 |
| L | diamond_heavy | rbac | repeatable read | 5,776 | 3,348 | 3,348 |  | False | 0 |
| XL | shallow_wide | rebac_cte | read committed | 2,132 | 1,431 | 0 | 0.375 | False | 0 |
| XL | shallow_wide | rebac_cte | repeatable read | 2,623 | 1,842 | 1,842 |  | False | 0 |
| XL | shallow_wide | rebac_closure | read committed | 8,422 | 5,634 | 0 | 0.042 | False | 0 |
| XL | shallow_wide | rebac_closure | repeatable read | 8,151 | 5,506 | 5,506 |  | False | 0 |
| XL | shallow_wide | rbac | read committed | 7,526 | 4,912 | 0 | 0.098 | False | 0 |
| XL | shallow_wide | rbac | repeatable read | 5,461 | 4,114 | 4,114 |  | False | 0 |
| XL | deep_narrow | rebac_cte | read committed | 3,264 | 2,232 | 0 | 0.074 | False | 0 |
| XL | deep_narrow | rebac_cte | repeatable read | 2,851 | 1,931 | 1,931 |  | False | 0 |
| XL | deep_narrow | rbac | read committed | 7,319 | 4,925 | 0 | 0.084 | False | 0 |
| XL | deep_narrow | rbac | repeatable read | 7,738 | 5,217 | 5,217 |  | False | 0 |
| XL | cyclic | rebac_cte | read committed | 2,947 | 2,000 | 0 | 0.208 | False | 0 |
| XL | cyclic | rebac_cte | repeatable read | 3,251 | 2,146 | 2,146 |  | False | 0 |
| XL | diamond_heavy | rebac_cte | read committed | 2,152 | 1,461 | 0 | 0.377 | False | 0 |
| XL | diamond_heavy | rebac_cte | repeatable read | 2,209 | 1,491 | 1,491 |  | False | 0 |
| XL | diamond_heavy | rbac | read committed | 11,314 | 7,427 | 0 | 0.047 | False | 0 |
| XL | diamond_heavy | rbac | repeatable read | 9,463 | 5,975 | 5,975 |  | False | 0 |
