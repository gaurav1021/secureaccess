# Write latency and rows touched (the 'do' half of each pair)

derived rows: closure rows (B) or user_roles + role_permissions rows (C); A derives nothing.

| scale | shape | op_type | strategy | n_ok | not_ok | p50_ms | p95_ms | p99_ms | rep_p50_min | rep_p50_max | rep_p95_min | rep_p95_max | statuses | mean_tuples_inserted | mean_tuples_revoked | mean_derived_inserted | mean_derived_deleted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | add_member | rebac_cte | 300 | 0 | 0.326 | 0.728 | 1.404 | 0.295 | 0.365 | 0.487 | 1.100 |  | 1.000 | 0.000 |  |  |
| S | shallow_wide | add_member | rebac_closure | 300 | 0 | 3.277 | 7.418 | 10.8 | 2.893 | 4.235 | 6.294 | 8.256 |  | 1.000 | 0.000 | 23.0 | 0.000 |
| S | shallow_wide | add_member | rbac | 300 | 0 | 2.636 | 6.432 | 15.4 | 2.373 | 3.102 | 6.243 | 6.958 |  | 1.000 | 0.000 | 0.940 | 0.000 |
| S | shallow_wide | grant_group_folder | rebac_cte | 300 | 0 | 0.328 | 0.616 | 1.073 | 0.298 | 0.354 | 0.428 | 0.744 |  | 1.000 | 0.000 |  |  |
| S | shallow_wide | grant_group_folder | rebac_closure | 300 | 0 | 3.907 | 14.8 | 32.2 | 3.674 | 4.345 | 14.5 | 16.1 |  | 1.000 | 0.000 | 197.3 | 0.000 |
| S | shallow_wide | grant_group_folder | rbac | 300 | 0 | 2.163 | 4.745 | 9.659 | 1.734 | 2.614 | 4.376 | 4.817 |  | 1.000 | 0.000 | 8.140 | 0.000 |
| S | shallow_wide | grant_user_document | rebac_cte | 300 | 0 | 0.339 | 0.609 | 2.645 | 0.305 | 0.354 | 0.455 | 0.895 |  | 1.000 | 0.000 |  |  |
| S | shallow_wide | grant_user_document | rebac_closure | 300 | 0 | 2.016 | 4.685 | 6.276 | 1.757 | 2.429 | 4.079 | 4.955 |  | 1.000 | 0.000 | 0.850 | 0.000 |
| S | shallow_wide | grant_user_document | rbac | 300 | 0 | 1.646 | 4.048 | 6.865 | 1.489 | 1.844 | 3.454 | 4.048 |  | 1.000 | 0.000 | 1.057 | 0.000 |
| S | shallow_wide | move_document | rebac_cte | 300 | 0 | 0.401 | 0.736 | 1.457 | 0.353 | 0.434 | 0.567 | 0.906 |  | 1.000 | 1.000 |  |  |
| S | shallow_wide | move_document | rebac_closure | 300 | 0 | 15.8 | 30.2 | 33.2 | 14.1 | 20.9 | 28.0 | 32.4 |  | 1.000 | 1.000 | 23.0 | 24.1 |
| S | shallow_wide | move_document | rbac | 300 | 0 | 22.3 | 30.2 | 40.8 | 20.8 | 23.2 | 29.1 | 32.2 |  | 1.000 | 1.000 | 2.040 | 2.040 |
| S | shallow_wide | remove_member | rebac_cte | 300 | 0 | 0.309 | 0.544 | 0.766 | 0.283 | 0.322 | 0.457 | 0.572 |  | 0.000 | 1.000 |  |  |
| S | shallow_wide | remove_member | rebac_closure | 300 | 0 | 22.4 | 45.3 | 55.2 | 19.6 | 30.1 | 34.7 | 51.5 |  | 0.000 | 1.000 | 0.000 | 24.4 |
| S | shallow_wide | remove_member | rbac | 300 | 0 | 22.8 | 32.5 | 54.8 | 22.1 | 23.7 | 30.0 | 32.9 |  | 0.000 | 1.000 | 0.000 | 0.900 |
| S | shallow_wide | revoke_group_folder | rebac_cte | 300 | 0 | 0.294 | 0.548 | 1.128 | 0.271 | 0.329 | 0.441 | 0.961 |  | 0.000 | 1.000 |  |  |
| S | shallow_wide | revoke_group_folder | rebac_closure | 300 | 0 | 14.7 | 31.9 | 54.3 | 13.5 | 20.3 | 28.3 | 33.6 |  | 0.000 | 1.000 | 0.000 | 168.5 |
| S | shallow_wide | revoke_group_folder | rbac | 300 | 0 | 22.6 | 34.2 | 37.8 | 21.2 | 23.1 | 29.4 | 35.5 |  | 0.000 | 1.000 | 0.000 | 9.180 |
| S | shallow_wide | revoke_user_document | rebac_cte | 300 | 0 | 0.310 | 0.594 | 1.004 | 0.279 | 0.338 | 0.437 | 0.708 |  | 0.000 | 1.000 |  |  |
| S | shallow_wide | revoke_user_document | rebac_closure | 300 | 0 | 11.8 | 25.3 | 34.1 | 9.865 | 15.7 | 19.6 | 26.1 |  | 0.000 | 1.000 | 0.000 | 1.150 |
| S | shallow_wide | revoke_user_document | rbac | 300 | 0 | 20.8 | 30.4 | 47.8 | 19.9 | 21.3 | 27.3 | 34.4 |  | 0.000 | 1.000 | 0.000 | 1.340 |
| S | deep_narrow | add_member | rebac_cte | 300 | 0 | 0.299 | 0.546 | 1.033 | 0.252 | 0.344 | 0.468 | 0.549 |  | 1.000 | 0.000 |  |  |
| S | deep_narrow | add_member | rebac_closure | 300 | 0 | 13.4 | 19.6 | 26.7 | 12.9 | 14.3 | 18.6 | 21.3 |  | 1.000 | 0.000 | 14.0 | 0.000 |
| S | deep_narrow | add_member | rbac | 300 | 0 | 17.8 | 22.3 | 26.9 | 17.2 | 17.9 | 21.1 | 25.4 |  | 1.000 | 0.000 | 0.760 | 0.000 |
| S | deep_narrow | grant_group_folder | rebac_cte | 300 | 0 | 0.319 | 0.569 | 0.769 | 0.267 | 0.343 | 0.513 | 0.638 |  | 1.000 | 0.000 |  |  |
| S | deep_narrow | grant_group_folder | rebac_closure | 300 | 0 | 15.1 | 275.4 | 371.9 | 14.5 | 15.9 | 262.0 | 300.7 |  | 1.000 | 0.000 | 135.0 | 0.000 |
| S | deep_narrow | grant_group_folder | rbac | 300 | 0 | 4.208 | 33.5 | 38.9 | 4.061 | 4.477 | 32.1 | 33.9 |  | 1.000 | 0.000 | 44.7 | 0.000 |
| S | deep_narrow | grant_user_document | rebac_cte | 300 | 0 | 0.317 | 0.636 | 1.865 | 0.258 | 0.339 | 0.542 | 0.714 |  | 1.000 | 0.000 |  |  |
| S | deep_narrow | grant_user_document | rebac_closure | 300 | 0 | 2.768 | 4.817 | 7.038 | 2.575 | 2.899 | 3.782 | 6.339 |  | 1.000 | 0.000 | 0.040 | 0.000 |
| S | deep_narrow | grant_user_document | rbac | 300 | 0 | 1.816 | 2.902 | 6.531 | 1.770 | 1.922 | 2.818 | 2.978 |  | 1.000 | 0.000 | 1.023 | 0.000 |
| S | deep_narrow | move_document | rebac_cte | 300 | 0 | 0.394 | 0.696 | 1.071 | 0.333 | 0.409 | 0.635 | 0.696 |  | 1.000 | 1.000 |  |  |
| S | deep_narrow | move_document | rebac_closure | 300 | 0 | 23.5 | 45.9 | 75.5 | 23.1 | 23.7 | 36.3 | 49.4 |  | 1.000 | 1.000 | 6.330 | 6.110 |
| S | deep_narrow | move_document | rbac | 300 | 0 | 23.5 | 30.1 | 36.9 | 23.2 | 23.7 | 28.5 | 32.1 |  | 1.000 | 1.000 | 5.450 | 6.590 |
| S | deep_narrow | remove_member | rebac_cte | 300 | 0 | 0.287 | 0.503 | 0.648 | 0.240 | 0.328 | 0.476 | 0.530 |  | 0.000 | 1.000 |  |  |
| S | deep_narrow | remove_member | rebac_closure | 300 | 0 | 76.3 | 152.2 | 178.6 | 74.3 | 86.8 | 145.0 | 174.5 |  | 0.000 | 1.000 | 0.000 | 48.1 |
| S | deep_narrow | remove_member | rbac | 300 | 0 | 33.2 | 42.4 | 52.3 | 32.5 | 33.7 | 41.1 | 42.8 |  | 0.000 | 1.000 | 0.000 | 1.690 |
| S | deep_narrow | revoke_group_folder | rebac_cte | 300 | 0 | 0.291 | 0.500 | 0.724 | 0.250 | 0.324 | 0.473 | 0.514 |  | 0.000 | 1.000 |  |  |
| S | deep_narrow | revoke_group_folder | rebac_closure | 300 | 0 | 39.9 | 263.7 | 686.9 | 38.8 | 43.8 | 221.5 | 269.9 |  | 0.000 | 1.000 | 0.000 | 66.9 |
| S | deep_narrow | revoke_group_folder | rbac | 300 | 0 | 35.7 | 198.8 | 236.2 | 34.7 | 37.0 | 193.5 | 200.6 |  | 0.000 | 1.000 | 0.000 | 27.4 |
| S | deep_narrow | revoke_user_document | rebac_cte | 300 | 0 | 0.301 | 0.543 | 1.045 | 0.236 | 0.325 | 0.518 | 0.574 |  | 0.000 | 1.000 |  |  |
| S | deep_narrow | revoke_user_document | rebac_closure | 300 | 0 | 14.0 | 25.3 | 33.6 | 13.9 | 14.3 | 22.8 | 28.6 |  | 0.000 | 1.000 | 0.000 | 0.490 |
| S | deep_narrow | revoke_user_document | rbac | 300 | 0 | 20.3 | 26.9 | 33.2 | 20.1 | 20.6 | 24.5 | 27.8 |  | 0.000 | 1.000 | 0.000 | 1.340 |
| S | cyclic | add_member | rebac_cte | 300 | 0 | 0.313 | 0.523 | 0.836 | 0.299 | 0.355 | 0.496 | 0.593 |  | 1.000 | 0.000 |  |  |
| S | cyclic | add_member | rebac_closure | 300 | 0 | 15.3 | 18.3 | 25.1 | 15.1 | 15.5 | 17.2 | 19.3 |  | 1.000 | 0.000 | 1.800 | 0.000 |
| S | cyclic | add_member | rbac | 300 | 0 | 19.3 | 22.4 | 26.4 | 18.8 | 19.4 | 21.5 | 23.4 |  | 1.000 | 0.000 | 0.810 | 0.000 |
| S | cyclic | grant_group_folder | rebac_cte | 300 | 0 | 0.314 | 0.590 | 0.875 | 0.296 | 0.363 | 0.543 | 0.593 |  | 1.000 | 0.000 |  |  |
| S | cyclic | grant_group_folder | rebac_closure | 300 | 0 | 5.036 | 61.8 | 234.5 | 4.993 | 5.310 | 57.0 | 61.8 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | cyclic | grant_group_folder | rbac | 300 | 0 | 2.522 | 16.6 | 41.0 | 2.517 | 2.557 | 12.3 | 16.6 |  | 1.000 | 0.000 | 25.3 | 0.000 |
| S | cyclic | grant_user_document | rebac_cte | 300 | 0 | 0.314 | 0.565 | 3.885 | 0.303 | 0.346 | 0.506 | 1.215 |  | 1.000 | 0.000 |  |  |
| S | cyclic | grant_user_document | rebac_closure | 300 | 0 | 2.688 | 4.211 | 6.144 | 2.563 | 2.794 | 3.857 | 4.629 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | cyclic | grant_user_document | rbac | 300 | 0 | 1.690 | 2.856 | 9.756 | 1.645 | 1.732 | 2.438 | 3.349 |  | 1.000 | 0.000 | 1.050 | 0.000 |
| S | cyclic | move_document | rebac_cte | 300 | 0 | 0.383 | 0.663 | 1.520 | 0.367 | 0.422 | 0.570 | 0.964 |  | 1.000 | 1.000 |  |  |
| S | cyclic | move_document | rebac_closure | 300 | 0 | 23.6 | 54.5 | 63.2 | 23.5 | 23.7 | 53.7 | 58.0 |  | 1.000 | 1.000 | 0.000 | 0.000 |
| S | cyclic | move_document | rbac | 300 | 0 | 22.5 | 28.5 | 31.9 | 22.3 | 22.9 | 26.7 | 28.6 |  | 1.000 | 1.000 | 1.870 | 1.870 |
| S | cyclic | remove_member | rebac_cte | 300 | 0 | 0.289 | 0.499 | 0.916 | 0.278 | 0.324 | 0.444 | 0.544 |  | 0.000 | 1.000 |  |  |
| S | cyclic | remove_member | rebac_closure | 300 | 0 | 103.3 | 155.2 | 170.4 | 100.1 | 108.6 | 152.1 | 157.3 |  | 0.000 | 1.000 | 0.000 | 24.8 |
| S | cyclic | remove_member | rbac | 300 | 0 | 33.4 | 41.9 | 49.9 | 32.8 | 36.0 | 37.3 | 42.5 |  | 0.000 | 1.000 | 0.000 | 1.130 |
| S | cyclic | revoke_group_folder | rebac_cte | 300 | 0 | 0.290 | 0.499 | 1.110 | 0.285 | 0.326 | 0.485 | 0.583 |  | 0.000 | 1.000 |  |  |
| S | cyclic | revoke_group_folder | rebac_closure | 300 | 0 | 23.4 | 135.6 | 815.9 | 22.2 | 24.0 | 133.2 | 140.2 |  | 0.000 | 1.000 | 0.000 | 396.2 |
| S | cyclic | revoke_group_folder | rbac | 300 | 0 | 22.9 | 144.5 | 161.5 | 22.6 | 23.5 | 138.7 | 155.3 |  | 0.000 | 1.000 | 0.000 | 33.0 |
| S | cyclic | revoke_user_document | rebac_cte | 300 | 0 | 0.291 | 0.523 | 0.778 | 0.281 | 0.330 | 0.453 | 0.618 |  | 0.000 | 1.000 |  |  |
| S | cyclic | revoke_user_document | rebac_closure | 300 | 0 | 14.4 | 38.2 | 51.1 | 14.4 | 14.5 | 32.8 | 42.8 |  | 0.000 | 1.000 | 0.000 | 0.480 |
| S | cyclic | revoke_user_document | rbac | 300 | 0 | 19.5 | 24.2 | 31.6 | 19.2 | 19.9 | 21.7 | 26.9 |  | 0.000 | 1.000 | 0.000 | 1.470 |
| S | diamond_heavy | add_member | rebac_cte | 300 | 0 | 0.316 | 0.471 | 1.014 | 0.242 | 0.332 | 0.443 | 0.572 |  | 1.000 | 0.000 |  |  |
| S | diamond_heavy | add_member | rebac_closure | 300 | 0 | 12.1 | 14.4 | 16.5 | 11.8 | 12.3 | 14.2 | 15.2 |  | 1.000 | 0.000 | 1.990 | 0.000 |
| S | diamond_heavy | add_member | rbac | 300 | 0 | 15.2 | 17.7 | 20.7 | 15.1 | 15.3 | 17.4 | 18.2 |  | 1.000 | 0.000 | 0.830 | 0.000 |
| S | diamond_heavy | grant_group_folder | rebac_cte | 300 | 0 | 0.319 | 0.485 | 0.799 | 0.231 | 0.331 | 0.422 | 0.490 |  | 1.000 | 0.000 |  |  |
| S | diamond_heavy | grant_group_folder | rebac_closure | 300 | 0 | 4.604 | 30.5 | 230.3 | 4.454 | 4.645 | 30.2 | 31.4 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | diamond_heavy | grant_group_folder | rbac | 300 | 0 | 2.758 | 31.2 | 34.8 | 2.563 | 2.936 | 29.9 | 31.8 |  | 1.000 | 0.000 | 17.3 | 0.000 |
| S | diamond_heavy | grant_user_document | rebac_cte | 300 | 0 | 0.319 | 0.577 | 1.038 | 0.239 | 0.332 | 0.491 | 0.674 |  | 1.000 | 0.000 |  |  |
| S | diamond_heavy | grant_user_document | rebac_closure | 300 | 0 | 2.836 | 4.595 | 5.956 | 2.714 | 2.959 | 3.809 | 5.259 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | diamond_heavy | grant_user_document | rbac | 300 | 0 | 1.825 | 2.889 | 10.5 | 1.760 | 1.912 | 2.822 | 2.952 |  | 1.000 | 0.000 | 0.997 | 0.000 |
| S | diamond_heavy | move_document | rebac_cte | 300 | 0 | 0.380 | 0.610 | 0.928 | 0.293 | 0.388 | 0.540 | 0.628 |  | 1.000 | 1.000 |  |  |
| S | diamond_heavy | move_document | rebac_closure | 300 | 0 | 22.2 | 31.0 | 49.2 | 22.0 | 22.4 | 30.3 | 31.1 |  | 1.000 | 1.000 | 0.000 | 0.000 |
| S | diamond_heavy | move_document | rbac | 300 | 0 | 22.7 | 29.2 | 36.0 | 22.7 | 22.9 | 27.4 | 33.1 |  | 1.000 | 1.000 | 3.950 | 4.450 |
| S | diamond_heavy | remove_member | rebac_cte | 300 | 0 | 0.300 | 0.447 | 0.876 | 0.212 | 0.314 | 0.405 | 0.531 |  | 0.000 | 1.000 |  |  |
| S | diamond_heavy | remove_member | rebac_closure | 300 | 0 | 60.9 | 104.1 | 129.3 | 59.8 | 62.3 | 102.7 | 105.1 |  | 0.000 | 1.000 | 0.000 | 23.3 |
| S | diamond_heavy | remove_member | rbac | 300 | 0 | 28.9 | 34.8 | 58.9 | 28.8 | 29.1 | 33.7 | 35.4 |  | 0.000 | 1.000 | 0.000 | 1.230 |
| S | diamond_heavy | revoke_group_folder | rebac_cte | 300 | 0 | 0.299 | 0.472 | 0.696 | 0.216 | 0.311 | 0.427 | 0.482 |  | 0.000 | 1.000 |  |  |
| S | diamond_heavy | revoke_group_folder | rebac_closure | 300 | 0 | 22.8 | 117.9 | 566.9 | 22.1 | 23.7 | 112.9 | 117.9 |  | 0.000 | 1.000 | 0.000 | 113.2 |
| S | diamond_heavy | revoke_group_folder | rbac | 300 | 0 | 27.6 | 154.1 | 160.2 | 27.3 | 28.2 | 151.5 | 156.6 |  | 0.000 | 1.000 | 0.000 | 33.1 |
| S | diamond_heavy | revoke_user_document | rebac_cte | 300 | 0 | 0.300 | 0.517 | 0.817 | 0.213 | 0.312 | 0.471 | 0.530 |  | 0.000 | 1.000 |  |  |
| S | diamond_heavy | revoke_user_document | rebac_closure | 300 | 0 | 14.0 | 18.7 | 32.5 | 13.7 | 14.4 | 17.5 | 22.0 |  | 0.000 | 1.000 | 0.000 | 0.610 |
| S | diamond_heavy | revoke_user_document | rbac | 300 | 0 | 19.8 | 23.3 | 45.2 | 19.6 | 20.0 | 22.9 | 25.2 |  | 0.000 | 1.000 | 0.000 | 1.560 |
| M | shallow_wide | add_member | rebac_cte | 300 | 0 | 0.349 | 0.555 | 0.872 | 0.245 | 0.374 | 0.414 | 0.621 |  | 1.000 | 0.000 |  |  |
| M | shallow_wide | add_member | rebac_closure | 300 | 0 | 8.413 | 32.6 | 44.4 | 8.390 | 8.413 | 30.8 | 33.7 |  | 1.000 | 0.000 | 116.2 | 0.000 |
| M | shallow_wide | add_member | rbac | 300 | 0 | 9.891 | 30.4 | 43.9 | 9.286 | 10.4 | 28.4 | 30.8 |  | 1.000 | 0.000 | 1.220 | 0.000 |
| M | shallow_wide | grant_group_folder | rebac_cte | 300 | 0 | 0.347 | 0.605 | 0.875 | 0.255 | 0.383 | 0.411 | 0.649 |  | 1.000 | 0.000 |  |  |
| M | shallow_wide | grant_group_folder | rebac_closure | 300 | 0 | 5.271 | 11.6 | 120.7 | 5.024 | 5.864 | 10.4 | 11.9 |  | 1.000 | 0.000 | 415.1 | 0.000 |
| M | shallow_wide | grant_group_folder | rbac | 300 | 0 | 2.154 | 3.998 | 26.1 | 2.130 | 2.167 | 3.593 | 4.006 |  | 1.000 | 0.000 | 18.0 | 0.000 |
| M | shallow_wide | grant_user_document | rebac_cte | 300 | 0 | 0.358 | 0.614 | 1.702 | 0.268 | 0.387 | 0.434 | 0.716 |  | 1.000 | 0.000 |  |  |
| M | shallow_wide | grant_user_document | rebac_closure | 300 | 0 | 2.929 | 4.425 | 7.950 | 2.827 | 2.958 | 4.335 | 5.238 |  | 1.000 | 0.000 | 0.870 | 0.000 |
| M | shallow_wide | grant_user_document | rbac | 300 | 0 | 1.628 | 2.606 | 4.503 | 1.608 | 1.671 | 2.412 | 2.714 |  | 1.000 | 0.000 | 1.097 | 0.000 |
| M | shallow_wide | move_document | rebac_cte | 300 | 0 | 0.421 | 0.667 | 1.348 | 0.315 | 0.460 | 0.507 | 0.753 |  | 1.000 | 1.000 |  |  |
| M | shallow_wide | move_document | rebac_closure | 300 | 0 | 21.1 | 53.9 | 133.7 | 20.9 | 21.8 | 52.1 | 55.0 |  | 1.000 | 1.000 | 159.5 | 162.9 |
| M | shallow_wide | move_document | rbac | 300 | 0 | 23.6 | 33.5 | 42.7 | 23.6 | 24.0 | 33.1 | 37.8 |  | 1.000 | 1.000 | 3.230 | 3.300 |
| M | shallow_wide | remove_member | rebac_cte | 300 | 0 | 0.330 | 0.556 | 0.759 | 0.240 | 0.385 | 0.379 | 0.635 |  | 0.000 | 1.000 |  |  |
| M | shallow_wide | remove_member | rebac_closure | 298 | 2 | 142.8 | 3,169 | 38,395 | 138.9 | 155.9 | 3,133 | 3,290 | timeout=2 | 0.000 | 1.000 | 0.000 | 168.4 |
| M | shallow_wide | remove_member | rbac | 300 | 0 | 27.6 | 44.1 | 55.1 | 27.5 | 27.8 | 42.4 | 48.2 |  | 0.000 | 1.000 | 0.000 | 1.460 |
| M | shallow_wide | revoke_group_folder | rebac_cte | 300 | 0 | 0.328 | 0.554 | 0.658 | 0.229 | 0.362 | 0.446 | 0.617 |  | 0.000 | 1.000 |  |  |
| M | shallow_wide | revoke_group_folder | rebac_closure | 300 | 0 | 19.7 | 108.2 | 264.2 | 19.2 | 20.2 | 60.6 | 112.6 |  | 0.000 | 1.000 | 0.000 | 335.0 |
| M | shallow_wide | revoke_group_folder | rbac | 300 | 0 | 21.3 | 27.6 | 34.8 | 21.0 | 21.7 | 26.0 | 27.8 |  | 0.000 | 1.000 | 0.000 | 8.390 |
| M | shallow_wide | revoke_user_document | rebac_cte | 300 | 0 | 0.327 | 0.586 | 0.715 | 0.243 | 0.365 | 0.390 | 0.605 |  | 0.000 | 1.000 |  |  |
| M | shallow_wide | revoke_user_document | rebac_closure | 300 | 0 | 13.4 | 17.5 | 114.2 | 12.9 | 13.9 | 17.3 | 17.6 |  | 0.000 | 1.000 | 0.000 | 1.320 |
| M | shallow_wide | revoke_user_document | rbac | 300 | 0 | 19.3 | 23.1 | 29.4 | 19.1 | 19.8 | 22.1 | 24.0 |  | 0.000 | 1.000 | 0.000 | 1.380 |
| M | deep_narrow | add_member | rebac_cte | 300 | 0 | 0.327 | 0.509 | 0.676 | 0.321 | 0.332 | 0.430 | 0.570 |  | 1.000 | 0.000 |  |  |
| M | deep_narrow | add_member | rebac_closure | 300 | 0 | 27.0 | 69.9 | 84.8 | 26.5 | 27.9 | 66.6 | 72.6 |  | 1.000 | 0.000 | 395.8 | 0.000 |
| M | deep_narrow | add_member | rbac | 300 | 0 | 29.0 | 77.1 | 88.6 | 28.7 | 30.0 | 76.2 | 77.3 |  | 1.000 | 0.000 | 3.890 | 0.000 |
| M | deep_narrow | grant_group_folder | rebac_cte | 300 | 0 | 0.330 | 0.529 | 0.879 | 0.327 | 0.332 | 0.520 | 0.537 |  | 1.000 | 0.000 |  |  |
| M | deep_narrow | grant_group_folder | rebac_closure | 300 | 0 | 19.6 | 290.2 | 875.3 | 18.0 | 20.6 | 258.5 | 303.4 |  | 1.000 | 0.000 | 2,541 | 0.000 |
| M | deep_narrow | grant_group_folder | rbac | 300 | 0 | 2.874 | 29.1 | 109.1 | 2.720 | 3.035 | 27.3 | 32.7 |  | 1.000 | 0.000 | 66.5 | 0.000 |
| M | deep_narrow | grant_user_document | rebac_cte | 300 | 0 | 0.335 | 0.558 | 0.978 | 0.327 | 0.340 | 0.518 | 0.599 |  | 1.000 | 0.000 |  |  |
| M | deep_narrow | grant_user_document | rebac_closure | 300 | 0 | 3.207 | 4.845 | 7.060 | 3.120 | 3.254 | 4.624 | 5.153 |  | 1.000 | 0.000 | 0.690 | 0.000 |
| M | deep_narrow | grant_user_document | rbac | 300 | 0 | 1.779 | 3.029 | 5.568 | 1.767 | 1.780 | 2.934 | 3.057 |  | 1.000 | 0.000 | 1.050 | 0.000 |
| M | deep_narrow | move_document | rebac_cte | 300 | 0 | 0.400 | 0.710 | 1.246 | 0.393 | 0.404 | 0.654 | 0.800 |  | 1.000 | 1.000 |  |  |
| M | deep_narrow | move_document | rebac_closure | 300 | 0 | 44.9 | 190.5 | 432.5 | 44.2 | 47.2 | 183.9 | 190.6 |  | 1.000 | 1.000 | 298.0 | 324.5 |
| M | deep_narrow | move_document | rbac | 300 | 0 | 30.9 | 64.7 | 77.5 | 29.3 | 33.7 | 54.3 | 70.5 |  | 1.000 | 1.000 | 14.5 | 14.9 |
| M | deep_narrow | remove_member | rebac_cte | 300 | 0 | 0.309 | 0.459 | 0.779 | 0.305 | 0.312 | 0.424 | 0.507 |  | 0.000 | 1.000 |  |  |
| M | deep_narrow | remove_member | rebac_closure | 300 | 0 | 188.1 | 465.4 | 1,420 | 186.0 | 191.7 | 439.8 | 470.1 |  | 0.000 | 1.000 | 0.000 | 551.5 |
| M | deep_narrow | remove_member | rbac | 300 | 0 | 42.7 | 62.7 | 73.9 | 41.8 | 43.4 | 61.1 | 64.7 |  | 0.000 | 1.000 | 0.000 | 4.590 |
| M | deep_narrow | revoke_group_folder | rebac_cte | 300 | 0 | 0.307 | 0.485 | 0.655 | 0.300 | 0.312 | 0.444 | 0.499 |  | 0.000 | 1.000 |  |  |
| M | deep_narrow | revoke_group_folder | rebac_closure | 300 | 0 | 43.8 | 409.2 | 1,076 | 42.3 | 45.5 | 405.9 | 414.8 |  | 0.000 | 1.000 | 0.000 | 3,104 |
| M | deep_narrow | revoke_group_folder | rbac | 300 | 0 | 33.1 | 224.4 | 413.4 | 32.2 | 35.9 | 210.4 | 224.4 |  | 0.000 | 1.000 | 0.000 | 55.3 |
| M | deep_narrow | revoke_user_document | rebac_cte | 300 | 0 | 0.312 | 0.491 | 0.659 | 0.308 | 0.315 | 0.425 | 0.529 |  | 0.000 | 1.000 |  |  |
| M | deep_narrow | revoke_user_document | rebac_closure | 300 | 0 | 14.5 | 18.1 | 34.2 | 14.4 | 14.7 | 17.6 | 19.4 |  | 0.000 | 1.000 | 0.000 | 1.030 |
| M | deep_narrow | revoke_user_document | rbac | 300 | 0 | 21.4 | 32.1 | 39.3 | 21.1 | 22.1 | 26.5 | 33.6 |  | 0.000 | 1.000 | 0.000 | 1.370 |
| M | cyclic | add_member | rebac_cte | 300 | 0 | 1.463 | 2.141 | 3.106 | 1.442 | 1.478 | 1.964 | 2.232 |  | 1.000 | 0.000 |  |  |
| M | cyclic | add_member | rebac_closure | 300 | 0 | 116.9 | 157.8 | 208.6 | 108.6 | 133.0 | 139.0 | 173.4 |  | 1.000 | 0.000 | 23.2 | 0.000 |
| M | cyclic | add_member | rbac | 300 | 0 | 176.3 | 215.3 | 252.3 | 174.5 | 182.4 | 185.5 | 225.8 |  | 1.000 | 0.000 | 0.800 | 0.000 |
| M | cyclic | grant_group_folder | rebac_cte | 300 | 0 | 1.450 | 1.992 | 2.263 | 1.432 | 1.473 | 1.913 | 2.018 |  | 1.000 | 0.000 |  |  |
| M | cyclic | grant_group_folder | rebac_closure | 300 | 0 | 8.998 | 1,389 | 2,651 | 8.743 | 9.140 | 1,373 | 1,418 |  | 1.000 | 0.000 | 1,740 | 0.000 |
| M | cyclic | grant_group_folder | rbac | 300 | 0 | 3.525 | 14.4 | 49.2 | 3.378 | 3.617 | 12.6 | 15.9 |  | 1.000 | 0.000 | 38.5 | 0.000 |
| M | cyclic | grant_user_document | rebac_cte | 300 | 0 | 1.458 | 2.122 | 2.754 | 1.436 | 1.474 | 1.862 | 2.370 |  | 1.000 | 0.000 |  |  |
| M | cyclic | grant_user_document | rebac_closure | 300 | 0 | 5.179 | 7.165 | 15.5 | 4.954 | 5.472 | 6.775 | 7.410 |  | 1.000 | 0.000 | 0.180 | 0.000 |
| M | cyclic | grant_user_document | rbac | 300 | 0 | 2.420 | 4.123 | 18.4 | 2.374 | 2.448 | 3.517 | 4.700 |  | 1.000 | 0.000 | 1.087 | 0.000 |
| M | cyclic | move_document | rebac_cte | 300 | 0 | 1.761 | 2.495 | 3.805 | 1.706 | 1.810 | 2.264 | 2.607 |  | 1.000 | 1.000 |  |  |
| M | cyclic | move_document | rebac_closure | 300 | 0 | 118.9 | 167.2 | 186.9 | 115.4 | 121.6 | 154.2 | 175.1 |  | 1.000 | 1.000 | 264.5 | 336.4 |
| M | cyclic | move_document | rbac | 300 | 0 | 44.4 | 59.5 | 73.4 | 43.7 | 44.8 | 56.2 | 61.9 |  | 1.000 | 1.000 | 5.820 | 6.230 |
| M | cyclic | remove_member | rebac_cte | 300 | 0 | 1.358 | 1.833 | 2.132 | 1.311 | 1.393 | 1.782 | 1.844 |  | 0.000 | 1.000 |  |  |
| M | cyclic | remove_member | rebac_closure | 300 | 0 | 1,113 | 1,337 | 1,633 | 1,098 | 1,141 | 1,140 | 1,442 |  | 0.000 | 1.000 | 0.000 | 21.7 |
| M | cyclic | remove_member | rbac | 300 | 0 | 616.2 | 755.8 | 831.3 | 586.6 | 636.3 | 636.3 | 787.4 |  | 0.000 | 1.000 | 0.000 | 0.800 |
| M | cyclic | revoke_group_folder | rebac_cte | 300 | 0 | 1.328 | 1.888 | 2.223 | 1.312 | 1.388 | 1.837 | 1.907 |  | 0.000 | 1.000 |  |  |
| M | cyclic | revoke_group_folder | rebac_closure | 300 | 0 | 121.5 | 1,550 | 23,022 | 106.3 | 149.5 | 1,316 | 1,550 |  | 0.000 | 1.000 | 0.000 | 5,537 |
| M | cyclic | revoke_group_folder | rbac | 300 | 0 | 39.0 | 135.8 | 190.1 | 37.9 | 39.8 | 129.0 | 136.2 |  | 0.000 | 1.000 | 0.000 | 33.3 |
| M | cyclic | revoke_user_document | rebac_cte | 300 | 0 | 1.343 | 2.008 | 2.515 | 1.310 | 1.400 | 1.863 | 2.100 |  | 0.000 | 1.000 |  |  |
| M | cyclic | revoke_user_document | rebac_closure | 300 | 0 | 19.7 | 27.3 | 35.9 | 19.2 | 21.4 | 25.7 | 28.0 |  | 0.000 | 1.000 | 0.000 | 0.720 |
| M | cyclic | revoke_user_document | rbac | 300 | 0 | 26.7 | 35.9 | 50.4 | 26.3 | 27.3 | 34.9 | 37.4 |  | 0.000 | 1.000 | 0.000 | 1.390 |
| M | diamond_heavy | add_member | rebac_cte | 300 | 0 | 0.333 | 0.531 | 0.810 | 0.313 | 0.351 | 0.508 | 0.581 |  | 1.000 | 0.000 |  |  |
| M | diamond_heavy | add_member | rebac_closure | 300 | 0 | 12.9 | 53.4 | 89.1 | 12.5 | 13.1 | 52.1 | 56.4 |  | 1.000 | 0.000 | 245.7 | 0.000 |
| M | diamond_heavy | add_member | rbac | 300 | 0 | 13.4 | 55.6 | 83.4 | 13.2 | 13.4 | 53.4 | 55.7 |  | 1.000 | 0.000 | 2.530 | 0.000 |
| M | diamond_heavy | grant_group_folder | rebac_cte | 300 | 0 | 0.334 | 0.595 | 0.768 | 0.316 | 0.351 | 0.527 | 0.644 |  | 1.000 | 0.000 |  |  |
| M | diamond_heavy | grant_group_folder | rebac_closure | 300 | 0 | 6.815 | 57.8 | 347.5 | 6.429 | 7.046 | 55.3 | 60.8 |  | 1.000 | 0.000 | 1,446 | 0.000 |
| M | diamond_heavy | grant_group_folder | rbac | 300 | 0 | 3.435 | 13.2 | 21.6 | 3.400 | 3.483 | 11.7 | 14.0 |  | 1.000 | 0.000 | 24.4 | 0.000 |
| M | diamond_heavy | grant_user_document | rebac_cte | 300 | 0 | 0.333 | 0.535 | 0.985 | 0.317 | 0.357 | 0.513 | 0.547 |  | 1.000 | 0.000 |  |  |
| M | diamond_heavy | grant_user_document | rebac_closure | 300 | 0 | 2.917 | 4.096 | 6.565 | 2.761 | 3.074 | 3.825 | 4.248 |  | 1.000 | 0.000 | 0.740 | 0.000 |
| M | diamond_heavy | grant_user_document | rbac | 300 | 0 | 2.509 | 3.538 | 9.340 | 2.473 | 2.600 | 3.232 | 4.062 |  | 1.000 | 0.000 | 1.073 | 0.000 |
| M | diamond_heavy | move_document | rebac_cte | 300 | 0 | 0.404 | 0.675 | 1.022 | 0.388 | 0.433 | 0.591 | 0.710 |  | 1.000 | 1.000 |  |  |
| M | diamond_heavy | move_document | rebac_closure | 300 | 0 | 30.3 | 82.9 | 403.3 | 29.7 | 31.6 | 70.9 | 83.1 |  | 1.000 | 1.000 | 236.8 | 243.0 |
| M | diamond_heavy | move_document | rbac | 300 | 0 | 51.4 | 80.6 | 90.2 | 50.9 | 52.0 | 79.7 | 81.4 |  | 1.000 | 1.000 | 9.720 | 10.5 |
| M | diamond_heavy | remove_member | rebac_cte | 300 | 0 | 0.306 | 0.489 | 0.582 | 0.291 | 0.329 | 0.477 | 0.494 |  | 0.000 | 1.000 |  |  |
| M | diamond_heavy | remove_member | rebac_closure | 297 | 3 | 150.2 | 2,961 | 3,961 | 142.4 | 154.8 | 2,824 | 2,998 | timeout=3 | 0.000 | 1.000 | 0.000 | 356.8 |
| M | diamond_heavy | remove_member | rbac | 300 | 0 | 45.3 | 67.4 | 72.7 | 44.4 | 45.7 | 66.6 | 68.3 |  | 0.000 | 1.000 | 0.000 | 3.200 |
| M | diamond_heavy | revoke_group_folder | rebac_cte | 300 | 0 | 0.313 | 0.535 | 0.786 | 0.290 | 0.324 | 0.465 | 0.546 |  | 0.000 | 1.000 |  |  |
| M | diamond_heavy | revoke_group_folder | rebac_closure | 300 | 0 | 30.6 | 209.4 | 1,243 | 30.4 | 32.0 | 195.8 | 211.4 |  | 0.000 | 1.000 | 0.000 | 2,002 |
| M | diamond_heavy | revoke_group_folder | rbac | 300 | 0 | 29.2 | 123.5 | 729.0 | 29.2 | 29.4 | 121.7 | 126.0 |  | 0.000 | 1.000 | 0.000 | 67.6 |
| M | diamond_heavy | revoke_user_document | rebac_cte | 300 | 0 | 0.311 | 0.539 | 0.733 | 0.290 | 0.340 | 0.471 | 0.594 |  | 0.000 | 1.000 |  |  |
| M | diamond_heavy | revoke_user_document | rebac_closure | 300 | 0 | 14.5 | 18.1 | 84.4 | 14.4 | 14.8 | 17.7 | 18.2 |  | 0.000 | 1.000 | 0.000 | 1.110 |
| M | diamond_heavy | revoke_user_document | rbac | 300 | 0 | 20.9 | 24.5 | 29.0 | 20.6 | 21.6 | 24.1 | 24.8 |  | 0.000 | 1.000 | 0.000 | 1.350 |
| L | shallow_wide | add_member | rebac_cte | 300 | 0 | 0.339 | 0.512 | 0.968 | 0.337 | 0.345 | 0.501 | 0.594 |  | 1.000 | 0.000 |  |  |
| L | shallow_wide | add_member | rebac_closure | 300 | 0 | 6.764 | 33.1 | 49.5 | 6.588 | 6.942 | 31.3 | 33.9 |  | 1.000 | 0.000 | 161.1 | 0.000 |
| L | shallow_wide | add_member | rbac | 300 | 0 | 4.372 | 28.5 | 32.1 | 4.282 | 4.617 | 28.4 | 28.7 |  | 1.000 | 0.000 | 1.930 | 0.000 |
| L | shallow_wide | grant_group_folder | rebac_cte | 300 | 0 | 0.337 | 0.559 | 0.872 | 0.328 | 0.346 | 0.498 | 0.596 |  | 1.000 | 0.000 |  |  |
| L | shallow_wide | grant_group_folder | rebac_closure | 300 | 0 | 6.134 | 9.608 | 17.0 | 5.902 | 6.542 | 8.303 | 10.5 |  | 1.000 | 0.000 | 246.3 | 0.000 |
| L | shallow_wide | grant_group_folder | rbac | 300 | 0 | 2.352 | 3.720 | 14.5 | 2.327 | 2.380 | 3.392 | 3.835 |  | 1.000 | 0.000 | 13.4 | 0.000 |
| L | shallow_wide | grant_user_document | rebac_cte | 300 | 0 | 0.361 | 0.570 | 0.756 | 0.337 | 0.377 | 0.525 | 0.574 |  | 1.000 | 0.000 |  |  |
| L | shallow_wide | grant_user_document | rebac_closure | 300 | 0 | 2.783 | 3.915 | 6.218 | 2.757 | 2.823 | 3.548 | 4.634 |  | 1.000 | 0.000 | 0.990 | 0.000 |
| L | shallow_wide | grant_user_document | rbac | 300 | 0 | 1.703 | 2.219 | 7.180 | 1.627 | 1.720 | 2.125 | 2.323 |  | 1.000 | 0.000 | 1.073 | 0.000 |
| L | shallow_wide | move_document | rebac_cte | 300 | 0 | 0.441 | 0.677 | 0.977 | 0.410 | 0.471 | 0.633 | 0.679 |  | 1.000 | 1.000 |  |  |
| L | shallow_wide | move_document | rebac_closure | 300 | 0 | 20.4 | 53.8 | 73.5 | 20.0 | 21.1 | 51.2 | 57.6 |  | 1.000 | 1.000 | 132.2 | 90.5 |
| L | shallow_wide | move_document | rbac | 300 | 0 | 26.3 | 38.1 | 42.8 | 26.0 | 26.7 | 37.1 | 38.1 |  | 1.000 | 1.000 | 4.250 | 4.240 |
| L | shallow_wide | remove_member | rebac_cte | 300 | 0 | 0.328 | 0.514 | 0.724 | 0.312 | 0.344 | 0.492 | 0.517 |  | 0.000 | 1.000 |  |  |
| L | shallow_wide | remove_member | rebac_closure | 299 | 1 | 51.8 | 1,114 | 34,720 | 47.9 | 55.2 | 858.5 | 1,129 | timeout=1 | 0.000 | 1.000 | 0.000 | 149.2 |
| L | shallow_wide | remove_member | rbac | 300 | 0 | 25.7 | 38.8 | 41.4 | 25.3 | 26.1 | 37.7 | 39.7 |  | 0.000 | 1.000 | 0.000 | 2.040 |
| L | shallow_wide | revoke_group_folder | rebac_cte | 300 | 0 | 0.309 | 0.485 | 0.602 | 0.302 | 0.321 | 0.462 | 0.496 |  | 0.000 | 1.000 |  |  |
| L | shallow_wide | revoke_group_folder | rebac_closure | 300 | 0 | 18.6 | 33.8 | 231.7 | 18.4 | 19.0 | 29.4 | 36.0 |  | 0.000 | 1.000 | 0.000 | 477.3 |
| L | shallow_wide | revoke_group_folder | rbac | 300 | 0 | 22.8 | 30.5 | 120.5 | 22.5 | 22.9 | 28.3 | 32.6 |  | 0.000 | 1.000 | 0.000 | 20.7 |
| L | shallow_wide | revoke_user_document | rebac_cte | 300 | 0 | 0.323 | 0.531 | 0.615 | 0.309 | 0.349 | 0.521 | 0.533 |  | 0.000 | 1.000 |  |  |
| L | shallow_wide | revoke_user_document | rebac_closure | 300 | 0 | 13.8 | 16.3 | 22.4 | 13.5 | 14.1 | 15.7 | 17.0 |  | 0.000 | 1.000 | 0.000 | 1.290 |
| L | shallow_wide | revoke_user_document | rbac | 300 | 0 | 20.3 | 23.3 | 26.7 | 20.0 | 20.4 | 22.7 | 23.8 |  | 0.000 | 1.000 | 0.000 | 1.290 |
| L | deep_narrow | add_member | rebac_cte | 300 | 0 | 0.331 | 0.525 | 0.880 | 0.267 | 0.355 | 0.514 | 0.534 |  | 1.000 | 0.000 |  |  |
| L | deep_narrow | add_member | rebac_closure | 300 | 0 | 59.7 | 193.9 | 251.3 | 54.8 | 62.4 | 169.6 | 219.3 |  | 1.000 | 0.000 | 987.8 | 0.000 |
| L | deep_narrow | add_member | rbac | 300 | 0 | 39.6 | 154.0 | 186.5 | 39.5 | 40.3 | 136.4 | 159.3 |  | 1.000 | 0.000 | 4.600 | 0.000 |
| L | deep_narrow | grant_group_folder | rebac_cte | 300 | 0 | 0.328 | 0.560 | 0.791 | 0.257 | 0.353 | 0.481 | 0.631 |  | 1.000 | 0.000 |  |  |
| L | deep_narrow | grant_group_folder | rebac_closure | 300 | 0 | 32.7 | 463.8 | 1,254 | 32.7 | 33.2 | 442.5 | 470.5 |  | 1.000 | 0.000 | 3,268 | 0.000 |
| L | deep_narrow | grant_group_folder | rbac | 300 | 0 | 3.452 | 45.2 | 147.1 | 3.293 | 3.529 | 42.5 | 46.3 |  | 1.000 | 0.000 | 72.1 | 0.000 |
| L | deep_narrow | grant_user_document | rebac_cte | 300 | 0 | 0.352 | 0.541 | 0.908 | 0.290 | 0.388 | 0.528 | 0.604 |  | 1.000 | 0.000 |  |  |
| L | deep_narrow | grant_user_document | rebac_closure | 300 | 0 | 3.157 | 5.873 | 7.103 | 3.032 | 3.279 | 5.525 | 6.451 |  | 1.000 | 0.000 | 0.940 | 0.000 |
| L | deep_narrow | grant_user_document | rbac | 300 | 0 | 1.877 | 2.886 | 10.1 | 1.850 | 1.917 | 2.700 | 2.914 |  | 1.000 | 0.000 | 1.087 | 0.000 |
| L | deep_narrow | move_document | rebac_cte | 300 | 0 | 0.427 | 0.768 | 1.689 | 0.402 | 0.464 | 0.651 | 0.945 |  | 1.000 | 1.000 |  |  |
| L | deep_narrow | move_document | rebac_closure | 300 | 0 | 78.9 | 191.0 | 479.9 | 69.2 | 93.9 | 134.0 | 212.3 |  | 1.000 | 1.000 | 749.9 | 770.1 |
| L | deep_narrow | move_document | rbac | 300 | 0 | 51.6 | 105.5 | 139.1 | 48.5 | 53.7 | 97.9 | 105.9 |  | 1.000 | 1.000 | 16.9 | 16.9 |
| L | deep_narrow | remove_member | rebac_cte | 300 | 0 | 0.304 | 0.480 | 0.753 | 0.268 | 0.310 | 0.429 | 0.542 |  | 0.000 | 1.000 |  |  |
| L | deep_narrow | remove_member | rebac_closure | 300 | 0 | 195.4 | 523.1 | 2,605 | 192.4 | 200.4 | 506.5 | 524.1 |  | 0.000 | 1.000 | 0.000 | 1,005 |
| L | deep_narrow | remove_member | rbac | 300 | 0 | 48.6 | 100.8 | 113.5 | 46.7 | 49.0 | 98.7 | 105.7 |  | 0.000 | 1.000 | 0.000 | 4.230 |
| L | deep_narrow | revoke_group_folder | rebac_cte | 300 | 0 | 0.300 | 0.499 | 0.683 | 0.240 | 0.318 | 0.477 | 0.527 |  | 0.000 | 1.000 |  |  |
| L | deep_narrow | revoke_group_folder | rebac_closure | 300 | 0 | 56.3 | 536.3 | 902.1 | 53.5 | 57.7 | 507.9 | 556.3 |  | 0.000 | 1.000 | 0.000 | 3,389 |
| L | deep_narrow | revoke_group_folder | rbac | 300 | 0 | 38.2 | 284.3 | 584.1 | 35.8 | 39.1 | 268.1 | 284.7 |  | 0.000 | 1.000 | 0.000 | 58.5 |
| L | deep_narrow | revoke_user_document | rebac_cte | 300 | 0 | 0.305 | 0.520 | 0.860 | 0.257 | 0.332 | 0.491 | 0.538 |  | 0.000 | 1.000 |  |  |
| L | deep_narrow | revoke_user_document | rebac_closure | 300 | 0 | 13.3 | 25.0 | 122.7 | 13.0 | 13.4 | 23.4 | 25.9 |  | 0.000 | 1.000 | 0.000 | 1.570 |
| L | deep_narrow | revoke_user_document | rbac | 300 | 0 | 25.0 | 33.7 | 40.8 | 24.0 | 26.3 | 32.1 | 34.6 |  | 0.000 | 1.000 | 0.000 | 1.600 |
| L | cyclic | add_member | rebac_cte | 300 | 0 | 0.415 | 1.686 | 2.399 | 0.343 | 1.323 | 0.500 | 2.102 |  | 1.000 | 0.000 |  |  |
| L | cyclic | add_member | rbac | 300 | 0 | 1,529 | 2,046 | 2,243 | 1,524 | 1,556 | 1,574 | 2,194 |  | 1.000 | 0.000 | 22.9 | 0.000 |
| L | cyclic | grant_group_folder | rebac_cte | 300 | 0 | 0.403 | 1.739 | 2.675 | 0.350 | 1.313 | 0.481 | 2.473 |  | 1.000 | 0.000 |  |  |
| L | cyclic | grant_group_folder | rbac | 300 | 0 | 5.351 | 15.9 | 88.5 | 4.946 | 6.917 | 13.2 | 19.5 |  | 1.000 | 0.000 | 42.4 | 0.000 |
| L | cyclic | grant_user_document | rebac_cte | 300 | 0 | 0.422 | 1.855 | 3.703 | 0.352 | 1.313 | 0.510 | 2.653 |  | 1.000 | 0.000 |  |  |
| L | cyclic | grant_user_document | rbac | 300 | 0 | 4.318 | 7.697 | 15.6 | 3.987 | 5.170 | 6.227 | 8.578 |  | 1.000 | 0.000 | 1.080 | 0.000 |
| L | cyclic | move_document | rebac_cte | 300 | 0 | 0.529 | 1.877 | 2.587 | 0.419 | 1.621 | 0.631 | 2.366 |  | 1.000 | 1.000 |  |  |
| L | cyclic | move_document | rbac | 300 | 0 | 141.8 | 233.6 | 266.7 | 136.4 | 152.9 | 212.6 | 259.2 |  | 1.000 | 1.000 | 8.450 | 8.780 |
| L | cyclic | remove_member | rebac_cte | 300 | 0 | 0.362 | 1.595 | 2.609 | 0.311 | 1.215 | 0.499 | 2.051 |  | 0.000 | 1.000 |  |  |
| L | cyclic | remove_member | rbac | 298 | 2 | 32,407 | 46,017 | 51,899 | 32,224 | 33,094 | 36,223 | 49,517 | timeout=2 | 0.000 | 1.000 | 0.000 | 101.6 |
| L | cyclic | revoke_group_folder | rebac_cte | 300 | 0 | 0.353 | 1.684 | 2.517 | 0.305 | 1.246 | 0.435 | 2.315 |  | 0.000 | 1.000 |  |  |
| L | cyclic | revoke_group_folder | rbac | 300 | 0 | 50.4 | 200.8 | 273.3 | 48.4 | 54.5 | 148.6 | 231.4 |  | 0.000 | 1.000 | 0.000 | 47.7 |
| L | cyclic | revoke_user_document | rebac_cte | 300 | 0 | 0.373 | 1.605 | 1.873 | 0.323 | 1.256 | 0.489 | 1.843 |  | 0.000 | 1.000 |  |  |
| L | cyclic | revoke_user_document | rbac | 300 | 0 | 24.3 | 37.2 | 46.0 | 23.1 | 28.9 | 32.6 | 42.3 |  | 0.000 | 1.000 | 0.000 | 1.390 |
| L | diamond_heavy | add_member | rebac_cte | 300 | 0 | 0.346 | 0.543 | 0.902 | 0.337 | 0.353 | 0.518 | 0.583 |  | 1.000 | 0.000 |  |  |
| L | diamond_heavy | add_member | rebac_closure | 300 | 0 | 48.6 | 336.7 | 430.5 | 46.4 | 51.4 | 314.2 | 349.3 |  | 1.000 | 0.000 | 1,040 | 0.000 |
| L | diamond_heavy | add_member | rbac | 300 | 0 | 50.3 | 280.2 | 324.9 | 44.3 | 52.0 | 274.1 | 280.7 |  | 1.000 | 0.000 | 5.550 | 0.000 |
| L | diamond_heavy | grant_group_folder | rebac_cte | 300 | 0 | 0.349 | 0.556 | 0.919 | 0.339 | 0.354 | 0.509 | 0.592 |  | 1.000 | 0.000 |  |  |
| L | diamond_heavy | grant_group_folder | rebac_closure | 300 | 0 | 13.7 | 542.7 | 1,322 | 13.0 | 14.3 | 485.7 | 572.5 |  | 1.000 | 0.000 | 2,278 | 0.000 |
| L | diamond_heavy | grant_group_folder | rbac | 300 | 0 | 3.670 | 19.1 | 144.4 | 3.033 | 6.086 | 18.2 | 21.9 |  | 1.000 | 0.000 | 69.9 | 0.000 |
| L | diamond_heavy | grant_user_document | rebac_cte | 300 | 0 | 0.362 | 0.547 | 1.086 | 0.354 | 0.375 | 0.530 | 0.610 |  | 1.000 | 0.000 |  |  |
| L | diamond_heavy | grant_user_document | rebac_closure | 300 | 0 | 3.780 | 6.201 | 7.913 | 3.742 | 3.819 | 6.035 | 6.559 |  | 1.000 | 0.000 | 0.900 | 0.000 |
| L | diamond_heavy | grant_user_document | rbac | 300 | 0 | 2.119 | 5.276 | 10.7 | 1.949 | 4.593 | 2.782 | 5.632 |  | 1.000 | 0.000 | 1.057 | 0.000 |
| L | diamond_heavy | move_document | rebac_cte | 300 | 0 | 0.447 | 0.678 | 1.311 | 0.419 | 0.467 | 0.620 | 0.689 |  | 1.000 | 1.000 |  |  |
| L | diamond_heavy | move_document | rebac_closure | 300 | 0 | 73.4 | 248.9 | 738.5 | 70.1 | 76.1 | 207.3 | 419.6 |  | 1.000 | 1.000 | 921.9 | 806.0 |
| L | diamond_heavy | move_document | rbac | 300 | 0 | 181.6 | 371.5 | 416.7 | 158.3 | 200.1 | 336.8 | 387.8 |  | 1.000 | 1.000 | 19.7 | 19.2 |
| L | diamond_heavy | remove_member | rebac_cte | 300 | 0 | 0.327 | 0.493 | 0.755 | 0.310 | 0.344 | 0.438 | 0.517 |  | 0.000 | 1.000 |  |  |
| L | diamond_heavy | remove_member | rebac_closure | 300 | 0 | 168.5 | 6,925 | 479,579 | 151.0 | 170.9 | 6,597 | 7,013 |  | 0.000 | 1.000 | 0.000 | 938.5 |
| L | diamond_heavy | remove_member | rbac | 300 | 0 | 111.4 | 247.5 | 309.9 | 110.1 | 115.6 | 244.2 | 248.7 |  | 0.000 | 1.000 | 0.000 | 6.130 |
| L | diamond_heavy | revoke_group_folder | rebac_cte | 300 | 0 | 0.320 | 0.523 | 0.691 | 0.305 | 0.331 | 0.478 | 0.596 |  | 0.000 | 1.000 |  |  |
| L | diamond_heavy | revoke_group_folder | rebac_closure | 297 | 3 | 48.3 | 1,041 | 4,268 | 46.1 | 48.6 | 781.1 | 1,032 | timeout=3 | 0.000 | 1.000 | 0.000 | 4,014 |
| L | diamond_heavy | revoke_group_folder | rbac | 300 | 0 | 41.1 | 185.7 | 1,654 | 40.7 | 41.9 | 183.4 | 192.0 |  | 0.000 | 1.000 | 0.000 | 104.4 |
| L | diamond_heavy | revoke_user_document | rebac_cte | 300 | 0 | 0.328 | 0.510 | 0.875 | 0.310 | 0.349 | 0.484 | 0.525 |  | 0.000 | 1.000 |  |  |
| L | diamond_heavy | revoke_user_document | rebac_closure | 300 | 0 | 15.2 | 24.1 | 31.6 | 14.8 | 15.3 | 21.2 | 24.3 |  | 0.000 | 1.000 | 0.000 | 1.300 |
| L | diamond_heavy | revoke_user_document | rbac | 300 | 0 | 25.1 | 31.5 | 42.0 | 24.6 | 26.3 | 29.7 | 31.7 |  | 0.000 | 1.000 | 0.000 | 1.330 |
| XL | shallow_wide | add_member | rebac_cte | 75 | 0 | 0.421 | 0.733 | 0.907 | 0.402 | 0.453 | 0.553 | 0.751 |  | 1.000 | 0.000 |  |  |
| XL | shallow_wide | add_member | rebac_closure | 75 | 0 | 3.846 | 31.3 | 110.1 | 3.489 | 4.543 | 21.6 | 93.3 |  | 1.000 | 0.000 | 127.7 | 0.000 |
| XL | shallow_wide | add_member | rbac | 75 | 0 | 2.731 | 21.1 | 30.0 | 2.489 | 4.774 | 15.9 | 28.7 |  | 1.000 | 0.000 | 2.000 | 0.000 |
| XL | shallow_wide | grant_group_folder | rebac_cte | 75 | 0 | 0.418 | 0.689 | 1.045 | 0.398 | 0.435 | 0.498 | 0.845 |  | 1.000 | 0.000 |  |  |
| XL | shallow_wide | grant_group_folder | rebac_closure | 75 | 0 | 3.662 | 15.6 | 50.1 | 3.183 | 4.057 | 5.362 | 19.3 |  | 1.000 | 0.000 | 284.5 | 0.000 |
| XL | shallow_wide | grant_group_folder | rbac | 75 | 0 | 1.507 | 5.354 | 5.743 | 1.349 | 2.424 | 2.883 | 5.531 |  | 1.000 | 0.000 | 8.320 | 0.000 |
| XL | shallow_wide | grant_user_document | rebac_cte | 75 | 0 | 0.425 | 0.957 | 9.860 | 0.412 | 0.435 | 0.626 | 1.119 |  | 1.000 | 0.000 |  |  |
| XL | shallow_wide | grant_user_document | rebac_closure | 75 | 0 | 1.602 | 6.660 | 36.9 | 1.458 | 1.695 | 1.755 | 17.7 |  | 1.000 | 0.000 | 1.000 | 0.000 |
| XL | shallow_wide | grant_user_document | rbac | 75 | 0 | 1.397 | 4.939 | 17.3 | 0.930 | 2.258 | 2.131 | 7.104 |  | 1.000 | 0.000 | 1.120 | 0.000 |
| XL | shallow_wide | move_document | rebac_cte | 75 | 0 | 0.545 | 0.988 | 2.200 | 0.514 | 0.557 | 0.833 | 0.992 |  | 1.000 | 1.000 |  |  |
| XL | shallow_wide | move_document | rebac_closure | 75 | 0 | 9.278 | 34.7 | 48.2 | 8.180 | 11.1 | 10.5 | 42.8 |  | 1.000 | 1.000 | 46.1 | 54.1 |
| XL | shallow_wide | move_document | rbac | 75 | 0 | 14.1 | 36.1 | 42.3 | 13.6 | 26.3 | 25.0 | 41.0 |  | 1.000 | 1.000 | 3.960 | 4.200 |
| XL | shallow_wide | remove_member | rebac_cte | 75 | 0 | 0.377 | 0.559 | 0.805 | 0.369 | 0.387 | 0.513 | 0.559 |  | 0.000 | 1.000 |  |  |
| XL | shallow_wide | remove_member | rebac_closure | 75 | 0 | 22.7 | 134.5 | 230.7 | 16.7 | 23.1 | 78.7 | 126.0 |  | 0.000 | 1.000 | 0.000 | 127.0 |
| XL | shallow_wide | remove_member | rbac | 75 | 0 | 18.1 | 43.5 | 48.5 | 15.7 | 28.1 | 30.1 | 46.3 |  | 0.000 | 1.000 | 0.000 | 2.040 |
| XL | shallow_wide | revoke_group_folder | rebac_cte | 75 | 0 | 0.374 | 0.611 | 0.844 | 0.357 | 0.385 | 0.523 | 0.716 |  | 0.000 | 1.000 |  |  |
| XL | shallow_wide | revoke_group_folder | rebac_closure | 75 | 0 | 7.384 | 96.5 | 162.0 | 6.637 | 8.179 | 68.0 | 95.2 |  | 0.000 | 1.000 | 0.000 | 887.7 |
| XL | shallow_wide | revoke_group_folder | rbac | 75 | 0 | 14.0 | 44.2 | 85.8 | 13.5 | 30.4 | 26.3 | 44.6 |  | 0.000 | 1.000 | 0.000 | 26.3 |
| XL | shallow_wide | revoke_user_document | rebac_cte | 75 | 0 | 0.364 | 0.620 | 1.180 | 0.359 | 0.396 | 0.578 | 0.862 |  | 0.000 | 1.000 |  |  |
| XL | shallow_wide | revoke_user_document | rebac_closure | 75 | 0 | 5.308 | 23.7 | 29.0 | 5.029 | 5.692 | 5.494 | 27.0 |  | 0.000 | 1.000 | 0.000 | 1.360 |
| XL | shallow_wide | revoke_user_document | rbac | 75 | 0 | 12.4 | 31.9 | 38.1 | 12.2 | 25.8 | 21.5 | 36.9 |  | 0.000 | 1.000 | 0.000 | 1.360 |
| XL | deep_narrow | add_member | rebac_cte | 75 | 0 | 0.430 | 0.754 | 1.584 | 0.402 | 0.489 | 0.579 | 1.100 |  | 1.000 | 0.000 |  |  |
| XL | deep_narrow | add_member | rbac | 75 | 0 | 34.0 | 155.4 | 216.1 | 28.0 | 39.6 | 145.5 | 148.7 |  | 1.000 | 0.000 | 4.120 | 0.000 |
| XL | deep_narrow | grant_group_folder | rebac_cte | 75 | 0 | 0.438 | 0.851 | 1.033 | 0.397 | 0.497 | 0.533 | 0.924 |  | 1.000 | 0.000 |  |  |
| XL | deep_narrow | grant_group_folder | rbac | 75 | 0 | 4.761 | 29.7 | 52.9 | 4.244 | 5.335 | 19.4 | 37.4 |  | 1.000 | 0.000 | 47.0 | 0.000 |
| XL | deep_narrow | grant_user_document | rebac_cte | 75 | 0 | 0.441 | 0.955 | 11.9 | 0.408 | 0.465 | 0.680 | 0.988 |  | 1.000 | 0.000 |  |  |
| XL | deep_narrow | grant_user_document | rbac | 75 | 0 | 1.860 | 4.632 | 15.1 | 1.581 | 2.112 | 2.133 | 5.158 |  | 1.000 | 0.000 | 1.080 | 0.000 |
| XL | deep_narrow | move_document | rebac_cte | 75 | 0 | 0.530 | 1.398 | 1.930 | 0.500 | 0.583 | 0.847 | 1.439 |  | 1.000 | 1.000 |  |  |
| XL | deep_narrow | move_document | rbac | 75 | 0 | 27.7 | 67.3 | 84.4 | 24.5 | 55.6 | 34.3 | 80.3 |  | 1.000 | 1.000 | 15.7 | 17.0 |
| XL | deep_narrow | remove_member | rebac_cte | 75 | 0 | 0.374 | 0.716 | 1.021 | 0.356 | 0.486 | 0.540 | 0.836 |  | 0.000 | 1.000 |  |  |
| XL | deep_narrow | remove_member | rbac | 75 | 0 | 44.5 | 79.4 | 101.4 | 38.9 | 54.2 | 69.1 | 93.0 |  | 0.000 | 1.000 | 0.000 | 4.720 |
| XL | deep_narrow | revoke_group_folder | rebac_cte | 75 | 0 | 0.370 | 0.736 | 0.983 | 0.344 | 0.404 | 0.668 | 0.835 |  | 0.000 | 1.000 |  |  |
| XL | deep_narrow | revoke_group_folder | rbac | 75 | 0 | 34.5 | 244.2 | 272.3 | 29.0 | 60.2 | 145.9 | 262.8 |  | 0.000 | 1.000 | 0.000 | 54.2 |
| XL | deep_narrow | revoke_user_document | rebac_cte | 75 | 0 | 0.392 | 0.743 | 1.260 | 0.348 | 0.413 | 0.618 | 0.768 |  | 0.000 | 1.000 |  |  |
| XL | deep_narrow | revoke_user_document | rbac | 75 | 0 | 20.5 | 63.7 | 96.4 | 17.4 | 45.2 | 22.4 | 89.8 |  | 0.000 | 1.000 | 0.000 | 1.360 |
| XL | cyclic | add_member | rebac_cte | 75 | 0 | 0.427 | 1.037 | 1.410 | 0.393 | 0.638 | 0.676 | 1.086 |  | 1.000 | 0.000 |  |  |
| XL | cyclic | grant_group_folder | rebac_cte | 75 | 0 | 0.436 | 1.118 | 2.600 | 0.381 | 0.502 | 0.569 | 1.490 |  | 1.000 | 0.000 |  |  |
| XL | cyclic | grant_user_document | rebac_cte | 75 | 0 | 0.446 | 1.855 | 8.159 | 0.404 | 1.039 | 0.763 | 1.988 |  | 1.000 | 0.000 |  |  |
| XL | cyclic | move_document | rebac_cte | 75 | 0 | 0.554 | 2.693 | 3.869 | 0.475 | 1.198 | 0.660 | 3.364 |  | 1.000 | 1.000 |  |  |
| XL | cyclic | remove_member | rebac_cte | 75 | 0 | 0.354 | 0.789 | 0.887 | 0.345 | 0.429 | 0.500 | 0.869 |  | 0.000 | 1.000 |  |  |
| XL | cyclic | revoke_group_folder | rebac_cte | 75 | 0 | 0.374 | 0.645 | 0.941 | 0.337 | 0.446 | 0.526 | 0.857 |  | 0.000 | 1.000 |  |  |
| XL | cyclic | revoke_user_document | rebac_cte | 75 | 0 | 0.396 | 1.261 | 2.228 | 0.353 | 0.800 | 0.490 | 2.044 |  | 0.000 | 1.000 |  |  |
| XL | diamond_heavy | add_member | rebac_cte | 75 | 0 | 0.410 | 1.415 | 2.264 | 0.328 | 0.483 | 1.016 | 1.413 |  | 1.000 | 0.000 |  |  |
| XL | diamond_heavy | add_member | rbac | 75 | 0 | 63.5 | 465.2 | 511.3 | 63.2 | 64.3 | 434.7 | 466.8 |  | 1.000 | 0.000 | 7.080 | 0.000 |
| XL | diamond_heavy | grant_group_folder | rebac_cte | 75 | 0 | 0.352 | 1.487 | 1.597 | 0.272 | 0.416 | 1.432 | 1.520 |  | 1.000 | 0.000 |  |  |
| XL | diamond_heavy | grant_group_folder | rbac | 75 | 0 | 3.048 | 10.0 | 12.9 | 2.649 | 3.229 | 8.390 | 11.1 |  | 1.000 | 0.000 | 24.2 | 0.000 |
| XL | diamond_heavy | grant_user_document | rebac_cte | 75 | 0 | 0.388 | 1.505 | 4.045 | 0.287 | 0.500 | 1.112 | 1.498 |  | 1.000 | 0.000 |  |  |
| XL | diamond_heavy | grant_user_document | rbac | 75 | 0 | 3.021 | 5.527 | 9.566 | 2.795 | 3.641 | 4.893 | 5.679 |  | 1.000 | 0.000 | 1.067 | 0.000 |
| XL | diamond_heavy | move_document | rebac_cte | 75 | 0 | 0.466 | 1.639 | 2.292 | 0.386 | 0.571 | 1.135 | 1.650 |  | 1.000 | 1.000 |  |  |
| XL | diamond_heavy | move_document | rbac | 75 | 0 | 34.0 | 92.7 | 141.6 | 33.6 | 34.4 | 88.5 | 92.9 |  | 1.000 | 1.000 | 23.6 | 19.2 |
| XL | diamond_heavy | remove_member | rebac_cte | 75 | 0 | 0.357 | 1.377 | 1.697 | 0.304 | 0.421 | 1.113 | 1.464 |  | 0.000 | 1.000 |  |  |
| XL | diamond_heavy | remove_member | rbac | 75 | 0 | 148.3 | 352.1 | 480.8 | 146.3 | 151.7 | 342.4 | 348.9 |  | 0.000 | 1.000 | 0.000 | 7.520 |
| XL | diamond_heavy | revoke_group_folder | rebac_cte | 75 | 0 | 0.319 | 1.355 | 1.473 | 0.234 | 0.385 | 0.972 | 1.368 |  | 0.000 | 1.000 |  |  |
| XL | diamond_heavy | revoke_group_folder | rbac | 75 | 0 | 36.8 | 163.4 | 191.1 | 35.8 | 38.5 | 122.9 | 163.1 |  | 0.000 | 1.000 | 0.000 | 26.6 |
| XL | diamond_heavy | revoke_user_document | rebac_cte | 75 | 0 | 0.345 | 1.422 | 1.462 | 0.245 | 0.463 | 1.243 | 1.433 |  | 0.000 | 1.000 |  |  |
| XL | diamond_heavy | revoke_user_document | rbac | 75 | 0 | 22.6 | 27.4 | 30.1 | 22.0 | 23.4 | 26.0 | 28.4 |  | 0.000 | 1.000 | 0.000 | 1.440 |
