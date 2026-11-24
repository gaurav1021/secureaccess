# Median ALLOW check latency (ms) by path depth

Depth: oracle minimum number of tuple edges from the object to the user.

| scale | shape | depth | rebac_cte | rebac_closure | rbac |
|---|---|---|---|---|---|
| S | shallow_wide | 1 | 1.223 | 0.085 | 0.096 |
| S | shallow_wide | 2 | 1.237 | 0.085 | 0.096 |
| S | shallow_wide | 3 | 1.275 | 0.085 | 0.095 |
| S | shallow_wide | 4 | 1.445 | 0.085 | 0.095 |
| S | deep_narrow | 1 | 1.678 | 0.093 | 0.108 |
| S | deep_narrow | 2 | 1.782 | 0.094 | 0.111 |
| S | deep_narrow | 3 | 2.035 | 0.094 | 0.106 |
| S | deep_narrow | 4 | 1.951 | 0.094 | 0.107 |
| S | deep_narrow | 5 | 1.952 | 0.092 | 0.109 |
| S | deep_narrow | 6 | 1.999 | 0.093 | 0.104 |
| S | deep_narrow | 7 | 1.875 | 0.092 | 0.107 |
| S | deep_narrow | 8 | 1.882 | 0.094 | 0.107 |
| S | deep_narrow | 9 | 1.832 | 0.094 | 0.109 |
| S | deep_narrow | 10 | 1.928 | 0.092 | 0.110 |
| S | deep_narrow | 11 | 1.902 | 0.092 | 0.108 |
| S | deep_narrow | 12 | 1.907 | 0.091 | 0.108 |
| S | deep_narrow | 13 | 1.927 | 0.093 | 0.107 |
| S | cyclic | 1 | 6.760 | 0.083 | 0.089 |
| S | cyclic | 2 | 7.353 | 0.083 | 0.089 |
| S | cyclic | 3 | 7.400 | 0.083 | 0.088 |
| S | cyclic | 4 | 7.506 | 0.083 | 0.090 |
| S | cyclic | 5 | 7.726 | 0.083 | 0.089 |
| S | cyclic | 6 | 7.461 | 0.083 | 0.089 |
| S | cyclic | 7 | 7.753 | 0.082 | 0.089 |
| S | cyclic | 8 | 7.339 | 0.083 | 0.088 |
| S | cyclic | 9 | 7.449 | 0.083 | 0.088 |
| S | cyclic | 10 | 7.316 | 0.082 | 0.089 |
| S | cyclic | 11 | 7.042 | 0.083 | 0.088 |
| S | diamond_heavy | 1 | 1.676 | 0.092 | 0.095 |
| S | diamond_heavy | 2 | 1.672 | 0.092 | 0.094 |
| S | diamond_heavy | 3 | 1.765 | 0.091 | 0.094 |
| S | diamond_heavy | 4 | 1.766 | 0.092 | 0.092 |
| S | diamond_heavy | 5 | 1.717 | 0.093 | 0.094 |
| S | diamond_heavy | 6 | 1.604 | 0.094 | 0.093 |
| S | diamond_heavy | 7 | 1.586 | 0.093 | 0.094 |
| S | diamond_heavy | 8 | 1.577 | 0.093 | 0.095 |
