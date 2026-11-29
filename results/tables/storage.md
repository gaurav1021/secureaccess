# Storage after load (pg_table_size = heap incl. TOAST/FSM/VM; pg_indexes_size)

Strategy A reads the shared tuple table only; B adds the closure; C adds the RBAC tables.
Rows are pg_class.reltuples after VACUUM ANALYZE.

| scale | shape | part | rows | heap_MB | index_MB | total_MB |
|---|---|---|---|---|---|---|
| S | shallow_wide | B: closure | 12,757 | 0.773 | 1.719 | 2.492 |
| S | shallow_wide | C: RBAC tables | 3,343 | 0.297 | 0.383 | 0.680 |
| S | shallow_wide | shared (other) | 1,088 | 0.289 | 0.211 | 0.500 |
| S | shallow_wide | shared (tuples) | 962 | 0.133 | 0.258 | 0.391 |
| S | deep_narrow | B: closure | 58,207 | 3.383 | 7.898 | 11.3 |
| S | deep_narrow | C: RBAC tables | 6,696 | 0.445 | 0.656 | 1.102 |
| S | deep_narrow | shared (other) | 1,126 | 0.289 | 0.211 | 0.500 |
| S | deep_narrow | shared (tuples) | 959 | 0.133 | 0.266 | 0.398 |
| S | cyclic | B: closure | 60,106 | 3.492 | 7.914 | 11.4 |
| S | cyclic | C: RBAC tables | 4,734 | 0.359 | 0.547 | 0.906 |
| S | cyclic | shared (other) | 1,088 | 0.289 | 0.211 | 0.500 |
| S | cyclic | shared (tuples) | 961 | 0.133 | 0.273 | 0.406 |
| S | diamond_heavy | B: closure | 41,306 | 2.414 | 5.375 | 7.789 |
| S | diamond_heavy | C: RBAC tables | 6,021 | 0.414 | 0.578 | 0.992 |
| S | diamond_heavy | shared (other) | 858 | 0.273 | 0.203 | 0.477 |
| S | diamond_heavy | shared (tuples) | 970 | 0.133 | 0.258 | 0.391 |
| M | shallow_wide | B: closure | 767,870 | 44.2 | 117.6 | 161.7 |
| M | shallow_wide | C: RBAC tables | 28,166 | 1.430 | 2.258 | 3.688 |
| M | shallow_wide | shared (other) | 10,914 | 0.844 | 0.695 | 1.539 |
| M | shallow_wide | shared (tuples) | 9,653 | 0.945 | 1.938 | 2.883 |
| M | deep_narrow | B: closure | 2,002,236 | 115.1 | 306.3 | 421.4 |
| M | deep_narrow | C: RBAC tables | 83,753 | 3.773 | 6.406 | 10.2 |
| M | deep_narrow | shared (other) | 11,296 | 0.859 | 0.711 | 1.570 |
| M | deep_narrow | shared (tuples) | 9,601 | 0.938 | 1.945 | 2.883 |
| M | cyclic | B: closure | 4,409,771 | 253.4 | 683.7 | 937.1 |
| M | cyclic | C: RBAC tables | 119,853 | 5.297 | 9.125 | 14.4 |
| M | cyclic | shared (other) | 10,914 | 0.844 | 0.695 | 1.539 |
| M | cyclic | shared (tuples) | 9,684 | 0.945 | 1.906 | 2.852 |
| M | diamond_heavy | B: closure | 1,175,927 | 67.6 | 179.6 | 247.2 |
| M | diamond_heavy | C: RBAC tables | 70,178 | 3.188 | 5.977 | 9.164 |
| M | diamond_heavy | shared (other) | 8,628 | 0.703 | 0.578 | 1.281 |
| M | diamond_heavy | shared (tuples) | 9,697 | 0.945 | 1.836 | 2.781 |
| L | shallow_wide | B: closure | 4,476,909 | 257.3 | 668.2 | 925.5 |
| L | shallow_wide | C: RBAC tables | 323,890 | 14.6 | 26.2 | 40.9 |
| L | shallow_wide | shared (other) | 109,186 | 6.234 | 5.469 | 11.7 |
| L | shallow_wide | shared (tuples) | 96,433 | 9.039 | 18.6 | 27.6 |
| L | deep_narrow | B: closure | 32,373,214 | 1,860 | 5,062 | 6,922 |
| L | deep_narrow | C: RBAC tables | 942,387 | 40.8 | 76.0 | 116.8 |
| L | deep_narrow | shared (other) | 112,996 | 6.453 | 5.680 | 12.1 |
| L | deep_narrow | shared (tuples) | 96,000 | 9.000 | 18.7 | 27.7 |
| L | cyclic | B: closure | 0 | 0.008 | 0.016 | 0.023 |
| L | cyclic | C: RBAC tables | 7,855,532 | 332.8 | 608.6 | 941.4 |
| L | cyclic | shared (other) | 109,186 | 6.234 | 5.469 | 11.7 |
| L | cyclic | shared (tuples) | 96,944 | 9.086 | 18.9 | 28.0 |
| L | diamond_heavy | B: closure | 35,464,204 | 2,038 | 5,614 | 7,651 |
| L | diamond_heavy | C: RBAC tables | 1,109,280 | 47.6 | 88.4 | 136.0 |
| L | diamond_heavy | shared (other) | 86,328 | 4.930 | 4.234 | 9.164 |
| L | diamond_heavy | shared (tuples) | 97,147 | 9.109 | 17.8 | 26.9 |
| XL | shallow_wide | B: closure | 36,053,600 | 2,072 | 5,286 | 7,358 |
| XL | shallow_wide | C: RBAC tables | 3,243,792 | 145.2 | 250.5 | 395.7 |
| XL | shallow_wide | shared (other) | 1,091,900 | 63.1 | 53.2 | 116.3 |
| XL | shallow_wide | shared (tuples) | 964,372 | 90.0 | 186.4 | 276.4 |
| XL | deep_narrow | B: closure | 0 | 0.008 | 0.016 | 0.023 |
| XL | deep_narrow | C: RBAC tables | 9,065,945 | 391.4 | 713.9 | 1,105 |
| XL | deep_narrow | shared (other) | 1,129,996 | 65.4 | 55.3 | 120.7 |
| XL | deep_narrow | shared (tuples) | 960,000 | 89.6 | 187.5 | 277.1 |
| XL | cyclic | B: closure | 0 | 0.008 | 0.016 | 0.023 |
| XL | cyclic | C: RBAC tables | 0 | 0.016 | 0.062 | 0.078 |
| XL | cyclic | shared (other) | 1,091,900 | 63.1 | 53.2 | 116.3 |
| XL | cyclic | shared (tuples) | 968,993 | 90.5 | 187.0 | 277.5 |
| XL | diamond_heavy | B: closure | 0 | 0.008 | 0.016 | 0.023 |
| XL | diamond_heavy | C: RBAC tables | 11,375,254 | 486.9 | 876.1 | 1,363 |
| XL | diamond_heavy | shared (other) | 863,328 | 49.3 | 40.9 | 90.2 |
| XL | diamond_heavy | shared (tuples) | 972,543 | 90.8 | 176.6 | 267.4 |
