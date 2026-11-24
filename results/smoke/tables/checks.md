# Check latency

All repetitions pooled; spread = min-max over repetitions of the per-repetition percentile.
wrong_answers: completed checks whose answer differs from the oracle's.

| scale | shape | strategy | n_ok | not_ok | p50_ms | p95_ms | p99_ms | rep_p50_min | rep_p50_max | rep_p95_min | rep_p95_max | statuses | wrong_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | rebac_cte | 15000 | 0 | 1.253 | 2.389 | 3.748 | 1.231 | 1.285 | 2.129 | 2.615 |  | 0 |
| S | shallow_wide | rebac_closure | 15000 | 0 | 0.085 | 0.186 | 0.253 | 0.082 | 0.091 | 0.179 | 0.194 |  | 0 |
| S | shallow_wide | rbac | 15000 | 0 | 0.096 | 0.205 | 0.281 | 0.094 | 0.098 | 0.201 | 0.213 |  | 0 |
| S | deep_narrow | rebac_cte | 15000 | 0 | 1.499 | 2.945 | 4.811 | 1.458 | 1.524 | 2.802 | 3.110 |  | 0 |
| S | deep_narrow | rebac_closure | 15000 | 0 | 0.093 | 0.180 | 0.240 | 0.092 | 0.097 | 0.166 | 0.204 |  | 0 |
| S | deep_narrow | rbac | 15000 | 0 | 0.106 | 0.190 | 0.245 | 0.103 | 0.111 | 0.181 | 0.208 |  | 0 |
| S | cyclic | rebac_cte | 15000 | 0 | 3.428 | 13.7 | 16.2 | 3.346 | 3.525 | 13.5 | 13.9 |  | 0 |
| S | cyclic | rebac_closure | 15000 | 0 | 0.083 | 0.171 | 0.234 | 0.081 | 0.090 | 0.159 | 0.180 |  | 0 |
| S | cyclic | rbac | 15000 | 0 | 0.087 | 0.184 | 0.232 | 0.086 | 0.095 | 0.177 | 0.191 |  | 0 |
| S | diamond_heavy | rebac_cte | 15000 | 0 | 1.436 | 2.860 | 4.265 | 1.391 | 1.473 | 2.549 | 3.072 |  | 0 |
| S | diamond_heavy | rebac_closure | 15000 | 0 | 0.092 | 0.195 | 0.299 | 0.083 | 0.103 | 0.170 | 0.209 |  | 0 |
| S | diamond_heavy | rbac | 15000 | 0 | 0.092 | 0.195 | 0.273 | 0.087 | 0.105 | 0.179 | 0.206 |  | 0 |
