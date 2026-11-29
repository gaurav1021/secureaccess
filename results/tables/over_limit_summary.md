# over_limit writes per configuration, strategy and operation (limit 30 s)

completed: writes of this kind that completed (status ok) in that phase; over_limit: those whose client-side time exceeded the statement timeout; after_undo_retry: of those, the ones that ran after an undo retry had removed the connection's timeout; max_seconds: the longest.

| scale | shape | strategy | op_type | source_phase | completed | over_limit | after_undo_retry | max_seconds |
|---|---|---|---|---|---|---|---|---|
| M | shallow_wide | rebac_closure | add_member | mixed | 170 | 2 | 2 | 64.6 |
| M | shallow_wide | rebac_closure | add_member | writes | 600 | 10 | 10 | 66.5 |
| M | shallow_wide | rebac_closure | remove_member | mixed | 170 | 1 | 1 | 38.7 |
| M | shallow_wide | rebac_closure | remove_member | writes | 596 | 4 | 4 | 41.4 |
| M | diamond_heavy | rebac_closure | add_member | mixed | 170 | 1 | 1 | 71.5 |
| M | diamond_heavy | rebac_closure | add_member | writes | 600 | 3 | 3 | 71.2 |
| L | shallow_wide | rebac_closure | add_member | mixed | 170 | 1 | 1 | 97.6 |
| L | shallow_wide | rebac_closure | add_member | writes | 600 | 3 | 3 | 99.7 |
| L | shallow_wide | rebac_closure | remove_member | mixed | 170 | 1 | 1 | 34.0 |
| L | shallow_wide | rebac_closure | remove_member | writes | 598 | 4 | 4 | 95.7 |
| L | cyclic | rbac | add_member | mixed | 2 | 1 | 1 | 32.8 |
| L | cyclic | rbac | add_member | writes | 600 | 233 | 233 | 50.4 |
| L | cyclic | rbac | remove_member | mixed | 2 | 1 | 1 | 31.3 |
| L | cyclic | rbac | remove_member | writes | 596 | 217 | 217 | 57.5 |
| L | diamond_heavy | rebac_closure | add_member | writes | 600 | 6 | 6 | 677.3 |
| L | diamond_heavy | rebac_closure | remove_member | writes | 600 | 6 | 6 | 1,064 |
