# Check latency by expected outcome

| scale | shape | strategy | outcome | n_ok | p50_ms | p95_ms | p99_ms | statuses |
|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | rebac_cte | allow | 7500 | 1.304 | 2.479 | 3.835 |  |
| S | shallow_wide | rebac_cte | deny | 7500 | 1.202 | 2.308 | 3.631 |  |
| S | shallow_wide | rebac_closure | allow | 7500 | 0.085 | 0.183 | 0.248 |  |
| S | shallow_wide | rebac_closure | deny | 7500 | 0.085 | 0.187 | 0.255 |  |
| S | shallow_wide | rbac | allow | 7500 | 0.096 | 0.208 | 0.288 |  |
| S | shallow_wide | rbac | deny | 7500 | 0.096 | 0.202 | 0.272 |  |
| S | deep_narrow | rebac_cte | allow | 7500 | 1.901 | 3.592 | 5.396 |  |
| S | deep_narrow | rebac_cte | deny | 7500 | 1.170 | 2.134 | 3.147 |  |
| S | deep_narrow | rebac_closure | allow | 7500 | 0.093 | 0.180 | 0.243 |  |
| S | deep_narrow | rebac_closure | deny | 7500 | 0.093 | 0.179 | 0.236 |  |
| S | deep_narrow | rbac | allow | 7500 | 0.108 | 0.193 | 0.249 |  |
| S | deep_narrow | rbac | deny | 7500 | 0.105 | 0.189 | 0.240 |  |
| S | cyclic | rebac_cte | allow | 7500 | 7.395 | 14.8 | 16.9 |  |
| S | cyclic | rebac_cte | deny | 7500 | 1.340 | 3.054 | 3.719 |  |
| S | cyclic | rebac_closure | allow | 7500 | 0.083 | 0.171 | 0.234 |  |
| S | cyclic | rebac_closure | deny | 7500 | 0.083 | 0.171 | 0.233 |  |
| S | cyclic | rbac | allow | 7500 | 0.089 | 0.188 | 0.234 |  |
| S | cyclic | rbac | deny | 7500 | 0.085 | 0.180 | 0.228 |  |
| S | diamond_heavy | rebac_cte | allow | 7500 | 1.674 | 3.435 | 4.759 |  |
| S | diamond_heavy | rebac_cte | deny | 7500 | 1.135 | 2.237 | 3.089 |  |
| S | diamond_heavy | rebac_closure | allow | 7500 | 0.092 | 0.194 | 0.297 |  |
| S | diamond_heavy | rebac_closure | deny | 7500 | 0.092 | 0.196 | 0.299 |  |
| S | diamond_heavy | rbac | allow | 7500 | 0.094 | 0.201 | 0.274 |  |
| S | diamond_heavy | rbac | deny | 7500 | 0.090 | 0.192 | 0.267 |  |
