# Check latency

All repetitions pooled; spread = min-max over repetitions of the per-repetition percentile.
wrong_answers: completed checks whose answer differs from the oracle's.

| scale | shape | strategy | n_ok | not_ok | p50_ms | p95_ms | p99_ms | rep_p50_min | rep_p50_max | rep_p95_min | rep_p95_max | statuses | wrong_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | rebac_cte | 15000 | 0 | 2.205 | 5.058 | 9.205 | 2.072 | 2.336 | 4.938 | 5.274 |  | 0 |
| S | shallow_wide | rebac_closure | 15000 | 0 | 0.099 | 0.248 | 0.427 | 0.092 | 0.103 | 0.238 | 0.253 |  | 0 |
| S | shallow_wide | rbac | 15000 | 0 | 0.104 | 0.265 | 0.419 | 0.097 | 0.109 | 0.257 | 0.272 |  | 0 |
| S | deep_narrow | rebac_cte | 15000 | 0 | 4.369 | 14.6 | 20.1 | 4.233 | 4.537 | 14.3 | 14.9 |  | 0 |
| S | deep_narrow | rebac_closure | 15000 | 0 | 0.145 | 0.327 | 0.636 | 0.137 | 0.155 | 0.297 | 0.348 |  | 0 |
| S | deep_narrow | rbac | 15000 | 0 | 0.152 | 0.353 | 0.752 | 0.143 | 0.161 | 0.310 | 0.397 |  | 0 |
| S | cyclic | rebac_cte | 15000 | 0 | 6.463 | 57.2 | 69.9 | 6.240 | 6.746 | 56.9 | 57.7 |  | 0 |
| S | cyclic | rebac_closure | 15000 | 0 | 0.133 | 0.297 | 0.562 | 0.132 | 0.135 | 0.288 | 0.306 |  | 0 |
| S | cyclic | rbac | 15000 | 0 | 0.140 | 0.305 | 0.548 | 0.139 | 0.141 | 0.299 | 0.313 |  | 0 |
| S | diamond_heavy | rebac_cte | 15000 | 0 | 3.882 | 10.1 | 13.2 | 3.824 | 3.915 | 9.832 | 10.2 |  | 0 |
| S | diamond_heavy | rebac_closure | 15000 | 0 | 0.133 | 0.301 | 0.610 | 0.131 | 0.141 | 0.285 | 0.332 |  | 0 |
| S | diamond_heavy | rbac | 15000 | 0 | 0.138 | 0.306 | 0.536 | 0.135 | 0.141 | 0.294 | 0.312 |  | 0 |
