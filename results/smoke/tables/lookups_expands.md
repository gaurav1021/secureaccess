# Lookup and expand latency

mean_result_size: mean number of objects (lookup) or users (expand) returned.

| op | scale | shape | strategy | n_ok | not_ok | p50_ms | p95_ms | p99_ms | rep_p50_min | rep_p50_max | rep_p95_min | rep_p95_max | statuses | mean_result_size |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| expand | S | shallow_wide | rebac_cte | 1500 | 0 | 2.320 | 4.622 | 6.599 | 1.800 | 2.652 | 3.661 | 5.420 |  | 29.7 |
| expand | S | shallow_wide | rebac_closure | 1500 | 0 | 0.163 | 0.374 | 0.581 | 0.144 | 0.240 | 0.290 | 0.467 |  | 29.7 |
| expand | S | shallow_wide | rbac | 1500 | 0 | 0.172 | 0.397 | 0.650 | 0.144 | 0.261 | 0.319 | 0.476 |  | 29.7 |
| expand | S | deep_narrow | rebac_cte | 1500 | 0 | 8.942 | 17.4 | 20.9 | 8.718 | 9.097 | 16.8 | 17.8 |  | 139.7 |
| expand | S | deep_narrow | rebac_closure | 1500 | 0 | 0.524 | 0.764 | 1.696 | 0.516 | 0.536 | 0.728 | 0.804 |  | 139.7 |
| expand | S | deep_narrow | rbac | 1500 | 0 | 0.602 | 0.926 | 1.798 | 0.591 | 0.622 | 0.864 | 0.973 |  | 139.7 |
| expand | S | cyclic | rebac_cte | 1500 | 0 | 53.0 | 71.3 | 127.2 | 52.2 | 54.1 | 59.6 | 121.2 |  | 150.0 |
| expand | S | cyclic | rebac_closure | 1500 | 0 | 0.532 | 0.813 | 2.231 | 0.497 | 0.568 | 0.747 | 0.873 |  | 150.0 |
| expand | S | cyclic | rbac | 1500 | 0 | 0.603 | 0.901 | 2.010 | 0.568 | 0.626 | 0.849 | 0.981 |  | 150.0 |
| expand | S | diamond_heavy | rebac_cte | 1500 | 0 | 7.796 | 12.9 | 16.1 | 7.690 | 7.910 | 12.3 | 13.7 |  | 150.0 |
| expand | S | diamond_heavy | rebac_closure | 1500 | 0 | 0.546 | 1.088 | 3.058 | 0.502 | 0.595 | 0.766 | 2.136 |  | 150.0 |
| expand | S | diamond_heavy | rbac | 1500 | 0 | 0.619 | 0.931 | 2.341 | 0.584 | 0.645 | 0.882 | 0.998 |  | 150.0 |
| lookup | S | shallow_wide | rebac_cte | 1500 | 0 | 3.248 | 6.057 | 12.6 | 2.939 | 3.424 | 5.424 | 6.690 |  | 58.3 |
| lookup | S | shallow_wide | rebac_closure | 1500 | 0 | 0.210 | 0.383 | 0.698 | 0.207 | 0.214 | 0.318 | 0.417 |  | 58.3 |
| lookup | S | shallow_wide | rbac | 1500 | 0 | 0.296 | 0.579 | 0.827 | 0.272 | 0.332 | 0.454 | 0.631 |  | 58.3 |
| lookup | S | deep_narrow | rebac_cte | 1500 | 0 | 36.7 | 50.1 | 60.8 | 36.4 | 36.8 | 48.8 | 51.9 |  | 275.8 |
| lookup | S | deep_narrow | rebac_closure | 1500 | 0 | 0.909 | 1.355 | 2.995 | 0.893 | 0.926 | 1.317 | 1.495 |  | 275.8 |
| lookup | S | deep_narrow | rbac | 1500 | 0 | 1.300 | 1.868 | 3.564 | 1.294 | 1.313 | 1.845 | 1.868 |  | 275.8 |
| lookup | S | cyclic | rebac_cte | 1500 | 0 | 280.9 | 317.2 | 499.1 | 279.5 | 281.9 | 299.4 | 420.4 |  | 282.3 |
| lookup | S | cyclic | rebac_closure | 1500 | 0 | 0.909 | 1.551 | 3.734 | 0.876 | 0.974 | 1.246 | 1.933 |  | 282.3 |
| lookup | S | cyclic | rbac | 1500 | 0 | 1.177 | 1.883 | 3.221 | 1.140 | 1.273 | 1.613 | 2.124 |  | 282.3 |
| lookup | S | diamond_heavy | rebac_cte | 1500 | 0 | 26.6 | 34.3 | 36.9 | 26.3 | 27.0 | 33.9 | 34.7 |  | 195.4 |
| lookup | S | diamond_heavy | rebac_closure | 1500 | 0 | 0.654 | 0.970 | 2.688 | 0.649 | 0.661 | 0.922 | 1.011 |  | 195.4 |
| lookup | S | diamond_heavy | rbac | 1500 | 0 | 0.893 | 1.342 | 2.919 | 0.883 | 0.904 | 1.298 | 1.388 |  | 195.4 |
