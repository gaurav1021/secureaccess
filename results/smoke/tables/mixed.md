# Mixed read:write workloads (total client-side time per sequence)

rank 1 = fastest strategy at that ratio. Write slots alternate the do and undo of a pair.

| scale | shape | ratio | strategy | ops | total_s | not_ok | ops_per_s | rank |
|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | 1:1 | rebac_cte | 2003 | 3.096 | 0 | 647.0 | 1 |
| S | shallow_wide | 1:1 | rebac_closure | 2003 | 12.3 | 0 | 163.4 | 2 |
| S | shallow_wide | 1:1 | rbac | 2003 | 18.8 | 0 | 106.5 | 3 |
| S | shallow_wide | 10:1 | rebac_cte | 2002 | 5.880 | 0 | 340.5 | 3 |
| S | shallow_wide | 10:1 | rebac_closure | 2002 | 1.778 | 0 | 1,126 | 1 |
| S | shallow_wide | 10:1 | rbac | 2002 | 2.751 | 0 | 727.8 | 2 |
| S | shallow_wide | 100:1 | rebac_cte | 2003 | 5.789 | 0 | 346.0 | 3 |
| S | shallow_wide | 100:1 | rebac_closure | 2003 | 0.473 | 0 | 4,237 | 1 |
| S | shallow_wide | 100:1 | rbac | 2003 | 0.624 | 0 | 3,212 | 2 |
| S | shallow_wide | 1000:1 | rebac_cte | 2002 | 4.220 | 0 | 474.4 | 3 |
| S | shallow_wide | 1000:1 | rebac_closure | 2002 | 0.280 | 0 | 7,156 | 1 |
| S | shallow_wide | 1000:1 | rbac | 2002 | 0.354 | 0 | 5,661 | 2 |
| S | deep_narrow | 1:1 | rebac_cte | 2003 | 6.505 | 0 | 307.9 | 1 |
| S | deep_narrow | 1:1 | rebac_closure | 2003 | 37.1 | 0 | 54.0 | 3 |
| S | deep_narrow | 1:1 | rbac | 2003 | 34.8 | 0 | 57.5 | 2 |
| S | deep_narrow | 10:1 | rebac_cte | 2002 | 10.7 | 0 | 187.7 | 3 |
| S | deep_narrow | 10:1 | rebac_closure | 2002 | 5.658 | 0 | 353.9 | 1 |
| S | deep_narrow | 10:1 | rbac | 2002 | 5.960 | 0 | 335.9 | 2 |
| S | deep_narrow | 100:1 | rebac_cte | 2003 | 11.2 | 0 | 179.3 | 3 |
| S | deep_narrow | 100:1 | rebac_closure | 2003 | 1.358 | 0 | 1,474 | 2 |
| S | deep_narrow | 100:1 | rbac | 2003 | 1.153 | 0 | 1,738 | 1 |
| S | deep_narrow | 1000:1 | rebac_cte | 2002 | 11.8 | 0 | 169.0 | 3 |
| S | deep_narrow | 1000:1 | rebac_closure | 2002 | 0.392 | 0 | 5,113 | 1 |
| S | deep_narrow | 1000:1 | rbac | 2002 | 0.424 | 0 | 4,717 | 2 |
| S | cyclic | 1:1 | rebac_cte | 2003 | 27.8 | 0 | 72.2 | 2 |
| S | cyclic | 1:1 | rebac_closure | 2003 | 33.0 | 0 | 60.7 | 3 |
| S | cyclic | 1:1 | rbac | 2003 | 25.3 | 0 | 79.2 | 1 |
| S | cyclic | 10:1 | rebac_cte | 2002 | 52.3 | 0 | 38.3 | 3 |
| S | cyclic | 10:1 | rebac_closure | 2002 | 5.405 | 0 | 370.4 | 2 |
| S | cyclic | 10:1 | rbac | 2002 | 3.716 | 0 | 538.8 | 1 |
| S | cyclic | 100:1 | rebac_cte | 2003 | 54.5 | 0 | 36.8 | 3 |
| S | cyclic | 100:1 | rebac_closure | 2003 | 0.673 | 0 | 2,978 | 1 |
| S | cyclic | 100:1 | rbac | 2003 | 0.708 | 0 | 2,829 | 2 |
| S | cyclic | 1000:1 | rebac_cte | 2002 | 53.5 | 0 | 37.4 | 3 |
| S | cyclic | 1000:1 | rebac_closure | 2002 | 0.362 | 0 | 5,525 | 1 |
| S | cyclic | 1000:1 | rbac | 2002 | 0.405 | 0 | 4,944 | 2 |
| S | diamond_heavy | 1:1 | rebac_cte | 2003 | 5.405 | 0 | 370.6 | 1 |
| S | diamond_heavy | 1:1 | rebac_closure | 2003 | 27.0 | 0 | 74.3 | 2 |
| S | diamond_heavy | 1:1 | rbac | 2003 | 29.7 | 0 | 67.4 | 3 |
| S | diamond_heavy | 10:1 | rebac_cte | 2002 | 8.324 | 0 | 240.5 | 3 |
| S | diamond_heavy | 10:1 | rebac_closure | 2002 | 4.146 | 0 | 482.8 | 1 |
| S | diamond_heavy | 10:1 | rbac | 2002 | 5.101 | 0 | 392.5 | 2 |
| S | diamond_heavy | 100:1 | rebac_cte | 2003 | 8.751 | 0 | 228.9 | 3 |
| S | diamond_heavy | 100:1 | rebac_closure | 2003 | 0.684 | 0 | 2,927 | 1 |
| S | diamond_heavy | 100:1 | rbac | 2003 | 0.786 | 0 | 2,549 | 2 |
| S | diamond_heavy | 1000:1 | rebac_cte | 2002 | 8.908 | 0 | 224.8 | 3 |
| S | diamond_heavy | 1000:1 | rebac_closure | 2002 | 0.360 | 0 | 5,569 | 1 |
| S | diamond_heavy | 1000:1 | rbac | 2002 | 0.410 | 0 | 4,877 | 2 |
