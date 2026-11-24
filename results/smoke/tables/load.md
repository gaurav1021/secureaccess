# Load and build steps

| scale | shape | step | seconds | rows | status | detail |
|---|---|---|---|---|---|---|
| S | cyclic | copy_load | 0.083 | 961.0 | ok | entities=546 seed=4152817364 |
| S | cyclic | build_rebac_closure | 1.449 | 60,106 | ok |  |
| S | cyclic | build_rbac | 0.249 | 4,122 | ok |  |
| S | cyclic | vacuum_analyze | 0.108 |  | ok |  |
| S | deep_narrow | copy_load | 0.094 | 959.0 | ok | entities=565 seed=1208067860 |
| S | deep_narrow | build_rebac_closure | 1.940 | 58,207 | ok |  |
| S | deep_narrow | build_rbac | 0.466 | 6,097 | ok |  |
| S | deep_narrow | vacuum_analyze | 0.105 |  | ok |  |
| S | diamond_heavy | copy_load | 0.078 | 970.0 | ok | entities=431 seed=1748869503 |
| S | diamond_heavy | build_rebac_closure | 1.084 | 41,306 | ok |  |
| S | diamond_heavy | build_rbac | 0.274 | 5,546 | ok |  |
| S | diamond_heavy | vacuum_analyze | 0.115 |  | ok |  |
| S | shallow_wide | copy_load | 0.064 | 962.0 | ok | entities=546 seed=4204293793 |
| S | shallow_wide | build_rebac_closure | 0.196 | 12,757 | ok |  |
| S | shallow_wide | build_rbac | 0.131 | 2,748 | ok |  |
| S | shallow_wide | vacuum_analyze | 0.061 |  | ok |  |
