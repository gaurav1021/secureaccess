# Storage after load (pg_table_size = heap incl. TOAST/FSM/VM; pg_indexes_size)

Strategy A reads the shared tuple table only; B adds the closure; C adds the RBAC tables.
Rows are pg_class.reltuples after VACUUM ANALYZE.

| scale | shape | part | rows | heap_MB | index_MB | total_MB |
|---|---|---|---|---|---|---|
| S | shallow_wide | B: closure | 12757 | 0.773 | 1.719 | 2.492 |
| S | shallow_wide | C: RBAC tables | 3343 | 0.297 | 0.383 | 0.680 |
| S | shallow_wide | shared (other) | 1088 | 0.289 | 0.211 | 0.500 |
| S | shallow_wide | shared (tuples) | 962 | 0.133 | 0.258 | 0.391 |
| S | deep_narrow | B: closure | 58207 | 3.383 | 7.898 | 11.3 |
| S | deep_narrow | C: RBAC tables | 6696 | 0.445 | 0.656 | 1.102 |
| S | deep_narrow | shared (other) | 1126 | 0.289 | 0.211 | 0.500 |
| S | deep_narrow | shared (tuples) | 959 | 0.133 | 0.266 | 0.398 |
| S | cyclic | B: closure | 60106 | 3.492 | 7.914 | 11.4 |
| S | cyclic | C: RBAC tables | 4734 | 0.359 | 0.547 | 0.906 |
| S | cyclic | shared (other) | 1088 | 0.289 | 0.211 | 0.500 |
| S | cyclic | shared (tuples) | 961 | 0.133 | 0.273 | 0.406 |
| S | diamond_heavy | B: closure | 41306 | 2.414 | 5.375 | 7.789 |
| S | diamond_heavy | C: RBAC tables | 6021 | 0.414 | 0.578 | 0.992 |
| S | diamond_heavy | shared (other) | 858 | 0.273 | 0.203 | 0.477 |
| S | diamond_heavy | shared (tuples) | 970 | 0.133 | 0.258 | 0.391 |
