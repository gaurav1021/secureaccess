# Lookup and expand latency

mean_result_size: mean number of objects (lookup) or users (expand) returned.

| op | scale | shape | strategy | n_ok | not_ok | p50_ms | p95_ms | p99_ms | rep_p50_min | rep_p50_max | rep_p95_min | rep_p95_max | statuses | mean_result_size |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| expand | S | shallow_wide | rebac_cte | 1500 | 0 | 1.302 | 2.355 | 3.609 | 1.260 | 1.320 | 2.222 | 2.569 |  | 29.7 |
| expand | S | shallow_wide | rebac_closure | 1500 | 0 | 0.161 | 0.316 | 0.443 | 0.141 | 0.176 | 0.309 | 0.320 |  | 29.7 |
| expand | S | shallow_wide | rbac | 1500 | 0 | 0.173 | 0.344 | 0.464 | 0.149 | 0.202 | 0.327 | 0.368 |  | 29.7 |
| expand | S | deep_narrow | rebac_cte | 1500 | 0 | 2.150 | 4.060 | 6.257 | 2.075 | 2.239 | 3.357 | 4.491 |  | 139.7 |
| expand | S | deep_narrow | rebac_closure | 1500 | 0 | 0.321 | 0.429 | 0.496 | 0.311 | 0.349 | 0.405 | 0.440 |  | 139.7 |
| expand | S | deep_narrow | rbac | 1500 | 0 | 0.390 | 0.497 | 0.618 | 0.372 | 0.409 | 0.483 | 0.512 |  | 139.7 |
| expand | S | cyclic | rebac_cte | 1500 | 0 | 10.5 | 16.6 | 18.3 | 9.776 | 11.2 | 16.3 | 17.3 |  | 150.0 |
| expand | S | cyclic | rebac_closure | 1500 | 0 | 0.373 | 0.468 | 0.565 | 0.364 | 0.396 | 0.454 | 0.493 |  | 150.0 |
| expand | S | cyclic | rbac | 1500 | 0 | 0.395 | 0.488 | 0.625 | 0.390 | 0.398 | 0.472 | 0.495 |  | 150.0 |
| expand | S | diamond_heavy | rebac_cte | 1500 | 0 | 2.059 | 4.135 | 5.499 | 2.027 | 2.086 | 3.712 | 4.256 |  | 150.0 |
| expand | S | diamond_heavy | rebac_closure | 1500 | 0 | 0.350 | 0.465 | 0.572 | 0.326 | 0.386 | 0.428 | 0.501 |  | 150.0 |
| expand | S | diamond_heavy | rbac | 1500 | 0 | 0.403 | 0.496 | 0.605 | 0.397 | 0.408 | 0.471 | 0.507 |  | 150.0 |
| lookup | S | shallow_wide | rebac_cte | 1500 | 0 | 1.934 | 4.446 | 5.918 | 1.927 | 1.947 | 4.106 | 4.557 |  | 58.3 |
| lookup | S | shallow_wide | rebac_closure | 1500 | 0 | 0.202 | 0.353 | 0.597 | 0.184 | 0.227 | 0.341 | 0.364 |  | 58.3 |
| lookup | S | shallow_wide | rbac | 1500 | 0 | 0.276 | 0.465 | 0.758 | 0.252 | 0.304 | 0.448 | 0.469 |  | 58.3 |
| lookup | S | deep_narrow | rebac_cte | 1500 | 0 | 22.8 | 37.5 | 43.1 | 21.2 | 25.3 | 34.9 | 38.6 |  | 275.8 |
| lookup | S | deep_narrow | rebac_closure | 1500 | 0 | 0.641 | 0.745 | 0.832 | 0.625 | 0.667 | 0.711 | 0.777 |  | 275.8 |
| lookup | S | deep_narrow | rbac | 1500 | 0 | 0.851 | 1.071 | 1.357 | 0.835 | 0.893 | 0.950 | 1.148 |  | 275.8 |
| lookup | S | cyclic | rebac_cte | 1500 | 0 | 129.9 | 153.5 | 163.4 | 129.3 | 130.2 | 152.9 | 155.0 |  | 282.3 |
| lookup | S | cyclic | rebac_closure | 1500 | 0 | 0.638 | 0.745 | 0.879 | 0.616 | 0.650 | 0.726 | 0.761 |  | 282.3 |
| lookup | S | cyclic | rbac | 1500 | 0 | 0.784 | 0.926 | 1.142 | 0.779 | 0.788 | 0.923 | 0.927 |  | 282.3 |
| lookup | S | diamond_heavy | rebac_cte | 1500 | 0 | 15.9 | 25.0 | 28.8 | 15.5 | 16.0 | 24.2 | 25.4 |  | 195.4 |
| lookup | S | diamond_heavy | rebac_closure | 1500 | 0 | 0.474 | 0.563 | 0.673 | 0.459 | 0.498 | 0.554 | 0.578 |  | 195.4 |
| lookup | S | diamond_heavy | rbac | 1500 | 0 | 0.622 | 0.755 | 1.001 | 0.604 | 0.635 | 0.714 | 0.844 |  | 195.4 |
