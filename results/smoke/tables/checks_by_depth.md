# Median ALLOW check latency (ms) by path depth

Depth: oracle minimum number of tuple edges from the object to the user.

| scale | shape | depth | rebac_cte | rebac_closure | rbac |
|---|---|---|---|---|---|
| S | shallow_wide | 1 | 2.030 | 0.099 | 0.106 |
| S | shallow_wide | 2 | 2.128 | 0.098 | 0.103 |
| S | shallow_wide | 3 | 2.328 | 0.099 | 0.103 |
| S | shallow_wide | 4 | 3.752 | 0.097 | 0.102 |
| S | deep_narrow | 1 | 6.245 | 0.147 | 0.154 |
| S | deep_narrow | 2 | 7.277 | 0.144 | 0.152 |
| S | deep_narrow | 3 | 9.010 | 0.143 | 0.154 |
| S | deep_narrow | 4 | 8.741 | 0.145 | 0.156 |
| S | deep_narrow | 5 | 8.706 | 0.144 | 0.153 |
| S | deep_narrow | 6 | 9.083 | 0.142 | 0.150 |
| S | deep_narrow | 7 | 8.443 | 0.145 | 0.150 |
| S | deep_narrow | 8 | 8.568 | 0.145 | 0.153 |
| S | deep_narrow | 9 | 8.243 | 0.143 | 0.158 |
| S | deep_narrow | 10 | 8.374 | 0.146 | 0.150 |
| S | deep_narrow | 11 | 8.233 | 0.145 | 0.153 |
| S | deep_narrow | 12 | 8.545 | 0.145 | 0.158 |
| S | deep_narrow | 13 | 8.685 | 0.142 | 0.153 |
| S | cyclic | 1 | 51.0 | 0.131 | 0.142 |
| S | cyclic | 2 | 53.2 | 0.135 | 0.145 |
| S | cyclic | 3 | 53.1 | 0.135 | 0.143 |
| S | cyclic | 4 | 52.6 | 0.134 | 0.145 |
| S | cyclic | 5 | 52.1 | 0.132 | 0.140 |
| S | cyclic | 6 | 50.7 | 0.131 | 0.141 |
| S | cyclic | 7 | 50.3 | 0.138 | 0.142 |
| S | cyclic | 8 | 49.4 | 0.133 | 0.142 |
| S | cyclic | 9 | 49.6 | 0.134 | 0.148 |
| S | cyclic | 10 | 49.4 | 0.135 | 0.142 |
| S | cyclic | 11 | 48.4 | 0.133 | 0.141 |
| S | diamond_heavy | 1 | 6.375 | 0.134 | 0.140 |
| S | diamond_heavy | 2 | 6.652 | 0.134 | 0.140 |
| S | diamond_heavy | 3 | 7.436 | 0.132 | 0.140 |
| S | diamond_heavy | 4 | 7.339 | 0.132 | 0.140 |
| S | diamond_heavy | 5 | 6.798 | 0.134 | 0.140 |
| S | diamond_heavy | 6 | 5.846 | 0.133 | 0.139 |
| S | diamond_heavy | 7 | 5.512 | 0.133 | 0.139 |
| S | diamond_heavy | 8 | 5.560 | 0.131 | 0.140 |
