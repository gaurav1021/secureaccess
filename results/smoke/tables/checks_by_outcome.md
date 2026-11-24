# Check latency by expected outcome

| scale | shape | strategy | outcome | n_ok | p50_ms | p95_ms | p99_ms | statuses |
|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | rebac_cte | allow | 7500 | 2.559 | 5.541 | 9.808 |  |
| S | shallow_wide | rebac_cte | deny | 7500 | 1.911 | 3.907 | 7.652 |  |
| S | shallow_wide | rebac_closure | allow | 7500 | 0.098 | 0.250 | 0.427 |  |
| S | shallow_wide | rebac_closure | deny | 7500 | 0.099 | 0.244 | 0.420 |  |
| S | shallow_wide | rbac | allow | 7500 | 0.104 | 0.265 | 0.419 |  |
| S | shallow_wide | rbac | deny | 7500 | 0.104 | 0.266 | 0.418 |  |
| S | deep_narrow | rebac_cte | allow | 7500 | 8.409 | 16.8 | 22.5 |  |
| S | deep_narrow | rebac_cte | deny | 7500 | 2.333 | 5.599 | 8.571 |  |
| S | deep_narrow | rebac_closure | allow | 7500 | 0.144 | 0.326 | 0.591 |  |
| S | deep_narrow | rebac_closure | deny | 7500 | 0.146 | 0.330 | 0.661 |  |
| S | deep_narrow | rbac | allow | 7500 | 0.153 | 0.359 | 0.746 |  |
| S | deep_narrow | rbac | deny | 7500 | 0.150 | 0.347 | 0.756 |  |
| S | cyclic | rebac_cte | allow | 7500 | 50.6 | 60.1 | 90.1 |  |
| S | cyclic | rebac_cte | deny | 7500 | 2.288 | 4.229 | 8.307 |  |
| S | cyclic | rebac_closure | allow | 7500 | 0.133 | 0.297 | 0.541 |  |
| S | cyclic | rebac_closure | deny | 7500 | 0.133 | 0.299 | 0.579 |  |
| S | cyclic | rbac | allow | 7500 | 0.142 | 0.308 | 0.551 |  |
| S | cyclic | rbac | deny | 7500 | 0.137 | 0.301 | 0.541 |  |
| S | diamond_heavy | rebac_cte | allow | 7500 | 6.294 | 11.3 | 14.4 |  |
| S | diamond_heavy | rebac_cte | deny | 7500 | 2.200 | 3.923 | 6.789 |  |
| S | diamond_heavy | rebac_closure | allow | 7500 | 0.133 | 0.294 | 0.546 |  |
| S | diamond_heavy | rebac_closure | deny | 7500 | 0.133 | 0.308 | 0.685 |  |
| S | diamond_heavy | rbac | allow | 7500 | 0.140 | 0.308 | 0.519 |  |
| S | diamond_heavy | rbac | deny | 7500 | 0.137 | 0.302 | 0.568 |  |
