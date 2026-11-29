# Load and build steps

| scale | shape | step | seconds | rows | status | detail |
|---|---|---|---|---|---|---|
| L | cyclic | copy_load | 6.325 | 96,944 | ok | entities=54595 seed=1394479951 |
| L | cyclic | build_rebac_closure | 1,800 | 27,814,562 | timeout | {"elapsed_s": 1800.1, "cap_s": 1800, "cap_kind": "reduced cap (planning probe projected this build far above the standard cap)", "rows_built": 27814562, "rows_per_s": 15452.0, "rows_inserted_by_table": {"rebac_closure.closure": 27814562}, "rolled_back": true, "error": "canceling statement due to statement timeout"} |
| L | cyclic | build_rbac | 259.9 | 7,795,945 | ok |  |
| L | cyclic | vacuum_analyze | 6.279 |  | ok |  |
| L | deep_narrow | copy_load | 2.533 | 96,000 | ok | entities=56500 seed=3648559863 |
| L | deep_narrow | build_rebac_closure | 1,833 | 32,373,887 | ok |  |
| L | deep_narrow | build_rbac | 45.4 | 881,198 | ok |  |
| L | deep_narrow | vacuum_analyze | 25.4 |  | ok |  |
| L | diamond_heavy | copy_load | 2.232 | 97,147 | ok | entities=43166 seed=2010611025 |
| L | diamond_heavy | build_rebac_closure | 2,008 | 35,464,781 | ok |  |
| L | diamond_heavy | build_rbac | 42.3 | 1,061,756 | ok |  |
| L | diamond_heavy | vacuum_analyze | 33.0 |  | ok |  |
| L | shallow_wide | copy_load | 2.284 | 96,433 | ok | entities=54595 seed=3400656439 |
| L | shallow_wide | build_rebac_closure | 234.6 | 4,476,916 | ok |  |
| L | shallow_wide | build_rbac | 15.6 | 264,806 | ok |  |
| L | shallow_wide | vacuum_analyze | 4.293 |  | ok |  |
| M | cyclic | copy_load | 0.372 | 9,684 | ok | entities=5459 seed=2662863821 |
| M | cyclic | build_rebac_closure | 519.0 | 4,409,773 | ok |  |
| M | cyclic | build_rbac | 3.231 | 113,970 | ok |  |
| M | cyclic | vacuum_analyze | 3.744 |  | ok |  |
| M | deep_narrow | copy_load | 0.369 | 9,601 | ok | entities=5650 seed=232931706 |
| M | deep_narrow | build_rebac_closure | 96.1 | 2,002,236 | ok |  |
| M | deep_narrow | build_rbac | 3.605 | 77,684 | ok |  |
| M | deep_narrow | vacuum_analyze | 1.362 |  | ok |  |
| M | diamond_heavy | copy_load | 0.416 | 9,697 | ok | entities=4316 seed=3475907769 |
| M | diamond_heavy | build_rebac_closure | 54.2 | 1,175,927 | ok |  |
| M | diamond_heavy | build_rbac | 2.628 | 65,379 | ok |  |
| M | diamond_heavy | vacuum_analyze | 0.518 |  | ok |  |
| M | shallow_wide | copy_load | 0.347 | 9,653 | ok | entities=5459 seed=1472185677 |
| M | shallow_wide | build_rebac_closure | 34.0 | 767,870 | ok |  |
| M | shallow_wide | build_rbac | 1.440 | 22,252 | ok |  |
| M | shallow_wide | vacuum_analyze | 0.321 |  | ok |  |
| S | cyclic | copy_load | 0.096 | 961.0 | ok | entities=546 seed=4152817364 |
| S | cyclic | build_rebac_closure | 1.112 | 60,106 | ok |  |
| S | cyclic | build_rbac | 0.095 | 4,122 | ok |  |
| S | cyclic | vacuum_analyze | 0.099 |  | ok |  |
| S | deep_narrow | copy_load | 0.182 | 959.0 | ok | entities=565 seed=1208067860 |
| S | deep_narrow | build_rebac_closure | 1.132 | 58,207 | ok |  |
| S | deep_narrow | build_rbac | 0.244 | 6,097 | ok |  |
| S | deep_narrow | vacuum_analyze | 0.137 |  | ok |  |
| S | diamond_heavy | copy_load | 0.104 | 970.0 | ok | entities=431 seed=1748869503 |
| S | diamond_heavy | build_rebac_closure | 0.983 | 41,306 | ok |  |
| S | diamond_heavy | build_rbac | 0.096 | 5,546 | ok |  |
| S | diamond_heavy | vacuum_analyze | 0.078 |  | ok |  |
| S | shallow_wide | copy_load | 0.096 | 962.0 | ok | entities=546 seed=4204293793 |
| S | shallow_wide | build_rebac_closure | 0.226 | 12,757 | ok |  |
| S | shallow_wide | build_rbac | 0.082 | 2,748 | ok |  |
| S | shallow_wide | vacuum_analyze | 0.066 |  | ok |  |
| XL | cyclic | copy_load | 67.9 | 968,993 | ok | entities=545952 seed=482147318 |
| XL | cyclic | build_rebac_closure | 1,800 | 25,328,026 | timeout | {"elapsed_s": 1800.5, "cap_s": 1800, "cap_kind": "reduced cap (planning probe projected this build far above the standard cap)", "rows_built": 25328026, "rows_per_s": 14067.6, "rows_inserted_by_table": {"rebac_closure.closure": 25328026}, "rolled_back": true, "error": "canceling statement due to statement timeout"} |
| XL | cyclic | build_rbac | 1,805 | 0.000 | timeout | {"elapsed_s": 1804.5, "cap_s": 1800, "cap_kind": "reduced cap (planning probe projected this build far above the standard cap)", "rows_built": 0, "rows_per_s": 0.0, "rows_inserted_by_table": {"pg_temp.rbac_groups": 15000, "pg_temp.rbac_nodes": 1523808}, "rolled_back": true, "error": "canceling statement due to statement timeout"} |
| XL | cyclic | vacuum_analyze | 1.335 |  | ok |  |
| XL | deep_narrow | copy_load | 67.6 | 960,000 | ok | entities=565000 seed=518729749 |
| XL | deep_narrow | build_rebac_closure | 1,800 | 29,475,333 | timeout | {"elapsed_s": 1800.0, "cap_s": 1800, "cap_kind": "reduced cap (planning probe projected this build far above the standard cap)", "rows_built": 29475333, "rows_per_s": 16375.0, "rows_inserted_by_table": {"rebac_closure.closure": 29475333}, "rolled_back": true, "error": "canceling statement due to statement timeout"} |
| XL | deep_narrow | build_rbac | 529.0 | 8,454,464 | ok |  |
| XL | deep_narrow | vacuum_analyze | 6.424 |  | ok |  |
| XL | diamond_heavy | copy_load | 54.8 | 972,543 | ok | entities=431666 seed=4160053448 |
| XL | diamond_heavy | build_rebac_closure | 1,800 | 30,925,746 | timeout | {"elapsed_s": 1800.0, "cap_s": 1800, "cap_kind": "reduced cap (planning probe projected this build far above the standard cap)", "rows_built": 30925746, "rows_per_s": 17180.8, "rows_inserted_by_table": {"rebac_closure.closure": 30925746}, "rolled_back": true, "error": "canceling statement due to statement timeout"} |
| XL | diamond_heavy | build_rbac | 460.0 | 10,898,815 | ok |  |
| XL | diamond_heavy | vacuum_analyze | 5.608 |  | ok |  |
| XL | shallow_wide | copy_load | 66.5 | 964,372 | ok | entities=545952 seed=2445948074 |
| XL | shallow_wide | build_rebac_closure | 2,167 | 36,053,475 | ok |  |
| XL | shallow_wide | build_rbac | 179.7 | 2,653,864 | ok |  |
| XL | shallow_wide | vacuum_analyze | 23.8 |  | ok |  |
