# Mixed read:write workloads (total client-side time per sequence)

rank 1 = fastest strategy at that ratio. Write slots alternate the do and undo of a pair.

| scale | shape | ratio | strategy | ops | total_s | not_ok | ops_per_s | rank |
|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | 1:1 | rebac_cte | 2003 | 0.722 | 0 | 2,774 | 1 |
| S | shallow_wide | 1:1 | rebac_closure | 2003 | 6.663 | 0 | 300.6 | 2 |
| S | shallow_wide | 1:1 | rbac | 2003 | 7.213 | 0 | 277.7 | 3 |
| S | shallow_wide | 10:1 | rebac_cte | 2002 | 0.830 | 0 | 2,413 | 1 |
| S | shallow_wide | 10:1 | rebac_closure | 2002 | 0.964 | 0 | 2,076 | 2 |
| S | shallow_wide | 10:1 | rbac | 2002 | 1.436 | 0 | 1,394 | 3 |
| S | shallow_wide | 100:1 | rebac_cte | 2003 | 0.816 | 0 | 2,453 | 3 |
| S | shallow_wide | 100:1 | rebac_closure | 2003 | 0.349 | 0 | 5,731 | 1 |
| S | shallow_wide | 100:1 | rbac | 2003 | 0.378 | 0 | 5,292 | 2 |
| S | shallow_wide | 1000:1 | rebac_cte | 2002 | 0.848 | 0 | 2,360 | 3 |
| S | shallow_wide | 1000:1 | rebac_closure | 2002 | 0.250 | 0 | 8,018 | 1 |
| S | shallow_wide | 1000:1 | rbac | 2002 | 0.265 | 0 | 7,548 | 2 |
| S | deep_narrow | 1:1 | rebac_cte | 2003 | 1.509 | 0 | 1,327 | 1 |
| S | deep_narrow | 1:1 | rebac_closure | 2003 | 20.6 | 0 | 97.5 | 3 |
| S | deep_narrow | 1:1 | rbac | 2003 | 13.3 | 0 | 150.6 | 2 |
| S | deep_narrow | 10:1 | rebac_cte | 2002 | 2.184 | 0 | 916.9 | 1 |
| S | deep_narrow | 10:1 | rebac_closure | 2002 | 2.777 | 0 | 720.8 | 3 |
| S | deep_narrow | 10:1 | rbac | 2002 | 2.252 | 0 | 888.9 | 2 |
| S | deep_narrow | 100:1 | rebac_cte | 2003 | 2.182 | 0 | 917.9 | 3 |
| S | deep_narrow | 100:1 | rebac_closure | 2003 | 0.758 | 0 | 2,642 | 2 |
| S | deep_narrow | 100:1 | rbac | 2003 | 0.520 | 0 | 3,853 | 1 |
| S | deep_narrow | 1000:1 | rebac_cte | 2002 | 2.171 | 0 | 922.0 | 3 |
| S | deep_narrow | 1000:1 | rebac_closure | 2002 | 0.204 | 0 | 9,790 | 1 |
| S | deep_narrow | 1000:1 | rbac | 2002 | 0.209 | 0 | 9,560 | 2 |
| S | cyclic | 1:1 | rebac_cte | 2003 | 8.644 | 0 | 231.7 | 1 |
| S | cyclic | 1:1 | rebac_closure | 2003 | 16.9 | 0 | 118.8 | 3 |
| S | cyclic | 1:1 | rbac | 2003 | 10.9 | 0 | 183.0 | 2 |
| S | cyclic | 10:1 | rebac_cte | 2002 | 16.2 | 0 | 123.8 | 3 |
| S | cyclic | 10:1 | rebac_closure | 2002 | 2.505 | 0 | 799.3 | 2 |
| S | cyclic | 10:1 | rbac | 2002 | 1.930 | 0 | 1,037 | 1 |
| S | cyclic | 100:1 | rebac_cte | 2003 | 17.4 | 0 | 115.4 | 3 |
| S | cyclic | 100:1 | rebac_closure | 2003 | 0.395 | 0 | 5,072 | 2 |
| S | cyclic | 100:1 | rbac | 2003 | 0.389 | 0 | 5,148 | 1 |
| S | cyclic | 1000:1 | rebac_cte | 2002 | 18.1 | 0 | 110.7 | 3 |
| S | cyclic | 1000:1 | rebac_closure | 2002 | 0.227 | 0 | 8,825 | 1 |
| S | cyclic | 1000:1 | rbac | 2002 | 0.234 | 0 | 8,559 | 2 |
| S | diamond_heavy | 1:1 | rebac_cte | 2003 | 1.952 | 0 | 1,026 | 1 |
| S | diamond_heavy | 1:1 | rebac_closure | 2003 | 13.4 | 0 | 149.9 | 3 |
| S | diamond_heavy | 1:1 | rbac | 2003 | 11.5 | 0 | 174.5 | 2 |
| S | diamond_heavy | 10:1 | rebac_cte | 2002 | 2.800 | 0 | 714.9 | 3 |
| S | diamond_heavy | 10:1 | rebac_closure | 2002 | 2.090 | 0 | 957.7 | 2 |
| S | diamond_heavy | 10:1 | rbac | 2002 | 2.011 | 0 | 995.6 | 1 |
| S | diamond_heavy | 100:1 | rebac_cte | 2003 | 2.860 | 0 | 700.4 | 3 |
| S | diamond_heavy | 100:1 | rebac_closure | 2003 | 0.339 | 0 | 5,908 | 1 |
| S | diamond_heavy | 100:1 | rbac | 2003 | 0.408 | 0 | 4,913 | 2 |
| S | diamond_heavy | 1000:1 | rebac_cte | 2002 | 2.827 | 0 | 708.2 | 3 |
| S | diamond_heavy | 1000:1 | rebac_closure | 2002 | 0.197 | 0 | 10,177 | 1 |
| S | diamond_heavy | 1000:1 | rbac | 2002 | 0.206 | 0 | 9,737 | 2 |
