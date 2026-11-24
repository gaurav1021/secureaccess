# Write latency and rows touched (the 'do' half of each pair)

derived rows: closure rows (B) or user_roles + role_permissions rows (C); A derives nothing.

| scale | shape | op_type | strategy | n_ok | not_ok | p50_ms | p95_ms | p99_ms | rep_p50_min | rep_p50_max | rep_p95_min | rep_p95_max | statuses | mean_tuples_inserted | mean_tuples_revoked | mean_derived_inserted | mean_derived_deleted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | add_member | rebac_cte | 300 | 0 | 0.276 | 0.458 | 0.561 | 0.227 | 0.344 | 0.384 | 0.478 |  | 1.000 | 0.000 |  |  |
| S | shallow_wide | add_member | rebac_closure | 300 | 0 | 3.200 | 6.665 | 11.5 | 2.958 | 3.401 | 6.343 | 8.930 |  | 1.000 | 0.000 | 23.0 | 0.000 |
| S | shallow_wide | add_member | rbac | 300 | 0 | 3.026 | 6.053 | 7.020 | 2.682 | 3.353 | 5.341 | 6.482 |  | 1.000 | 0.000 | 0.940 | 0.000 |
| S | shallow_wide | grant_group_folder | rebac_cte | 300 | 0 | 0.283 | 0.472 | 0.569 | 0.231 | 0.327 | 0.420 | 0.502 |  | 1.000 | 0.000 |  |  |
| S | shallow_wide | grant_group_folder | rebac_closure | 300 | 0 | 3.438 | 16.6 | 29.4 | 2.905 | 3.853 | 11.0 | 19.1 |  | 1.000 | 0.000 | 197.3 | 0.000 |
| S | shallow_wide | grant_group_folder | rbac | 300 | 0 | 2.288 | 4.110 | 4.905 | 2.102 | 2.415 | 3.688 | 4.760 |  | 1.000 | 0.000 | 8.140 | 0.000 |
| S | shallow_wide | grant_user_document | rebac_cte | 300 | 0 | 0.277 | 0.449 | 0.649 | 0.237 | 0.323 | 0.396 | 0.505 |  | 1.000 | 0.000 |  |  |
| S | shallow_wide | grant_user_document | rebac_closure | 300 | 0 | 1.872 | 3.300 | 5.232 | 1.636 | 2.008 | 3.066 | 3.585 |  | 1.000 | 0.000 | 0.850 | 0.000 |
| S | shallow_wide | grant_user_document | rbac | 300 | 0 | 1.546 | 2.510 | 7.172 | 1.509 | 1.572 | 2.267 | 2.973 |  | 1.000 | 0.000 | 1.057 | 0.000 |
| S | shallow_wide | move_document | rebac_cte | 300 | 0 | 0.341 | 0.535 | 1.140 | 0.287 | 0.400 | 0.519 | 0.564 |  | 1.000 | 1.000 |  |  |
| S | shallow_wide | move_document | rebac_closure | 300 | 0 | 16.1 | 31.5 | 45.3 | 15.1 | 16.8 | 23.7 | 38.5 |  | 1.000 | 1.000 | 23.0 | 24.1 |
| S | shallow_wide | move_document | rbac | 300 | 0 | 19.6 | 25.2 | 40.8 | 19.5 | 19.7 | 24.3 | 25.5 |  | 1.000 | 1.000 | 2.040 | 2.040 |
| S | shallow_wide | remove_member | rebac_cte | 300 | 0 | 0.264 | 0.406 | 0.447 | 0.214 | 0.316 | 0.373 | 0.406 |  | 0.000 | 1.000 |  |  |
| S | shallow_wide | remove_member | rebac_closure | 300 | 0 | 22.6 | 43.6 | 58.1 | 22.6 | 23.2 | 35.3 | 47.6 |  | 0.000 | 1.000 | 0.000 | 24.4 |
| S | shallow_wide | remove_member | rbac | 300 | 0 | 22.9 | 28.9 | 36.4 | 22.6 | 23.2 | 28.1 | 29.3 |  | 0.000 | 1.000 | 0.000 | 0.900 |
| S | shallow_wide | revoke_group_folder | rebac_cte | 300 | 0 | 0.258 | 0.419 | 0.500 | 0.212 | 0.311 | 0.382 | 0.455 |  | 0.000 | 1.000 |  |  |
| S | shallow_wide | revoke_group_folder | rebac_closure | 300 | 0 | 16.4 | 32.0 | 44.8 | 15.7 | 16.7 | 24.1 | 37.4 |  | 0.000 | 1.000 | 0.000 | 168.5 |
| S | shallow_wide | revoke_group_folder | rbac | 300 | 0 | 21.3 | 27.7 | 33.6 | 20.9 | 21.6 | 27.6 | 29.6 |  | 0.000 | 1.000 | 0.000 | 9.180 |
| S | shallow_wide | revoke_user_document | rebac_cte | 300 | 0 | 0.260 | 0.427 | 0.511 | 0.216 | 0.320 | 0.389 | 0.446 |  | 0.000 | 1.000 |  |  |
| S | shallow_wide | revoke_user_document | rebac_closure | 300 | 0 | 12.8 | 23.2 | 34.9 | 11.9 | 14.2 | 22.2 | 25.6 |  | 0.000 | 1.000 | 0.000 | 1.150 |
| S | shallow_wide | revoke_user_document | rbac | 300 | 0 | 17.9 | 22.5 | 27.8 | 17.8 | 18.1 | 22.1 | 22.9 |  | 0.000 | 1.000 | 0.000 | 1.340 |
| S | deep_narrow | add_member | rebac_cte | 300 | 0 | 0.460 | 0.745 | 1.103 | 0.354 | 0.503 | 0.694 | 0.813 |  | 1.000 | 0.000 |  |  |
| S | deep_narrow | add_member | rebac_closure | 300 | 0 | 14.0 | 23.9 | 59.0 | 13.3 | 14.9 | 19.2 | 26.6 |  | 1.000 | 0.000 | 14.0 | 0.000 |
| S | deep_narrow | add_member | rbac | 300 | 0 | 17.1 | 26.5 | 48.1 | 16.1 | 20.5 | 22.2 | 28.0 |  | 1.000 | 0.000 | 0.760 | 0.000 |
| S | deep_narrow | grant_group_folder | rebac_cte | 300 | 0 | 0.462 | 0.687 | 1.156 | 0.397 | 0.502 | 0.640 | 0.844 |  | 1.000 | 0.000 |  |  |
| S | deep_narrow | grant_group_folder | rebac_closure | 300 | 0 | 13.2 | 263.9 | 375.4 | 12.1 | 13.6 | 232.2 | 272.1 |  | 1.000 | 0.000 | 135.0 | 0.000 |
| S | deep_narrow | grant_group_folder | rbac | 300 | 0 | 4.768 | 36.0 | 41.1 | 4.152 | 5.502 | 33.7 | 37.3 |  | 1.000 | 0.000 | 44.7 | 0.000 |
| S | deep_narrow | grant_user_document | rebac_cte | 300 | 0 | 0.471 | 0.762 | 2.750 | 0.369 | 0.519 | 0.683 | 0.836 |  | 1.000 | 0.000 |  |  |
| S | deep_narrow | grant_user_document | rebac_closure | 300 | 0 | 2.093 | 4.278 | 7.713 | 2.003 | 2.197 | 3.284 | 4.709 |  | 1.000 | 0.000 | 0.040 | 0.000 |
| S | deep_narrow | grant_user_document | rbac | 300 | 0 | 1.490 | 4.098 | 13.7 | 1.437 | 1.602 | 2.143 | 6.599 |  | 1.000 | 0.000 | 1.023 | 0.000 |
| S | deep_narrow | move_document | rebac_cte | 300 | 0 | 0.558 | 0.878 | 1.715 | 0.464 | 0.620 | 0.831 | 0.958 |  | 1.000 | 1.000 |  |  |
| S | deep_narrow | move_document | rebac_closure | 300 | 0 | 23.8 | 46.2 | 74.5 | 23.0 | 24.2 | 41.4 | 50.7 |  | 1.000 | 1.000 | 6.330 | 6.110 |
| S | deep_narrow | move_document | rbac | 300 | 0 | 27.5 | 35.5 | 63.7 | 27.0 | 28.4 | 33.0 | 37.5 |  | 1.000 | 1.000 | 5.450 | 6.590 |
| S | deep_narrow | remove_member | rebac_cte | 300 | 0 | 0.441 | 0.633 | 1.013 | 0.360 | 0.473 | 0.547 | 0.901 |  | 0.000 | 1.000 |  |  |
| S | deep_narrow | remove_member | rebac_closure | 300 | 0 | 88.6 | 163.3 | 276.0 | 85.7 | 92.0 | 150.0 | 176.2 |  | 0.000 | 1.000 | 0.000 | 48.1 |
| S | deep_narrow | remove_member | rbac | 300 | 0 | 49.3 | 68.9 | 99.2 | 48.1 | 51.8 | 55.4 | 74.7 |  | 0.000 | 1.000 | 0.000 | 1.690 |
| S | deep_narrow | revoke_group_folder | rebac_cte | 300 | 0 | 0.423 | 0.749 | 1.774 | 0.346 | 0.472 | 0.647 | 0.911 |  | 0.000 | 1.000 |  |  |
| S | deep_narrow | revoke_group_folder | rebac_closure | 300 | 0 | 39.6 | 273.2 | 544.9 | 38.8 | 41.1 | 181.4 | 274.3 |  | 0.000 | 1.000 | 0.000 | 66.9 |
| S | deep_narrow | revoke_group_folder | rbac | 300 | 0 | 58.6 | 397.1 | 474.6 | 54.5 | 59.7 | 388.8 | 403.8 |  | 0.000 | 1.000 | 0.000 | 27.4 |
| S | deep_narrow | revoke_user_document | rebac_cte | 300 | 0 | 0.423 | 0.708 | 1.223 | 0.331 | 0.477 | 0.657 | 0.960 |  | 0.000 | 1.000 |  |  |
| S | deep_narrow | revoke_user_document | rebac_closure | 300 | 0 | 13.6 | 35.2 | 81.4 | 12.5 | 14.5 | 27.1 | 35.6 |  | 0.000 | 1.000 | 0.000 | 0.490 |
| S | deep_narrow | revoke_user_document | rbac | 300 | 0 | 23.6 | 32.3 | 75.5 | 22.5 | 23.8 | 29.0 | 33.2 |  | 0.000 | 1.000 | 0.000 | 1.340 |
| S | cyclic | add_member | rebac_cte | 300 | 0 | 0.411 | 0.684 | 1.560 | 0.379 | 0.431 | 0.651 | 0.684 |  | 1.000 | 0.000 |  |  |
| S | cyclic | add_member | rebac_closure | 300 | 0 | 15.2 | 21.0 | 31.9 | 15.1 | 15.2 | 20.3 | 21.3 |  | 1.000 | 0.000 | 1.800 | 0.000 |
| S | cyclic | add_member | rbac | 300 | 0 | 21.7 | 27.6 | 29.8 | 21.1 | 22.8 | 26.2 | 29.2 |  | 1.000 | 0.000 | 0.810 | 0.000 |
| S | cyclic | grant_group_folder | rebac_cte | 300 | 0 | 0.423 | 0.656 | 0.999 | 0.410 | 0.439 | 0.611 | 0.687 |  | 1.000 | 0.000 |  |  |
| S | cyclic | grant_group_folder | rebac_closure | 300 | 0 | 5.009 | 52.8 | 204.7 | 4.609 | 5.455 | 50.4 | 52.8 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | cyclic | grant_group_folder | rbac | 300 | 0 | 2.065 | 37.2 | 53.6 | 2.035 | 2.171 | 15.8 | 39.6 |  | 1.000 | 0.000 | 25.3 | 0.000 |
| S | cyclic | grant_user_document | rebac_cte | 300 | 0 | 0.416 | 0.683 | 3.527 | 0.381 | 0.451 | 0.634 | 0.871 |  | 1.000 | 0.000 |  |  |
| S | cyclic | grant_user_document | rebac_closure | 300 | 0 | 1.979 | 4.827 | 7.513 | 1.937 | 2.038 | 3.291 | 5.631 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | cyclic | grant_user_document | rbac | 300 | 0 | 1.452 | 3.119 | 7.069 | 1.391 | 1.471 | 2.215 | 3.829 |  | 1.000 | 0.000 | 1.050 | 0.000 |
| S | cyclic | move_document | rebac_cte | 300 | 0 | 0.517 | 0.903 | 1.779 | 0.465 | 0.563 | 0.825 | 1.000 |  | 1.000 | 1.000 |  |  |
| S | cyclic | move_document | rebac_closure | 300 | 0 | 19.4 | 43.6 | 56.5 | 18.9 | 19.8 | 42.0 | 43.7 |  | 1.000 | 1.000 | 0.000 | 0.000 |
| S | cyclic | move_document | rbac | 300 | 0 | 24.4 | 32.2 | 44.4 | 24.0 | 24.7 | 31.1 | 32.6 |  | 1.000 | 1.000 | 1.870 | 1.870 |
| S | cyclic | remove_member | rebac_cte | 300 | 0 | 0.387 | 0.620 | 1.232 | 0.355 | 0.419 | 0.539 | 0.675 |  | 0.000 | 1.000 |  |  |
| S | cyclic | remove_member | rebac_closure | 300 | 0 | 115.4 | 157.7 | 176.2 | 114.1 | 117.6 | 151.0 | 163.7 |  | 0.000 | 1.000 | 0.000 | 24.8 |
| S | cyclic | remove_member | rbac | 300 | 0 | 46.0 | 55.6 | 62.8 | 45.4 | 47.0 | 52.9 | 56.8 |  | 0.000 | 1.000 | 0.000 | 1.130 |
| S | cyclic | revoke_group_folder | rebac_cte | 300 | 0 | 0.386 | 0.652 | 1.070 | 0.363 | 0.400 | 0.547 | 0.701 |  | 0.000 | 1.000 |  |  |
| S | cyclic | revoke_group_folder | rebac_closure | 300 | 0 | 24.2 | 139.3 | 840.3 | 23.5 | 25.2 | 136.7 | 144.7 |  | 0.000 | 1.000 | 0.000 | 396.2 |
| S | cyclic | revoke_group_folder | rbac | 300 | 0 | 28.4 | 258.5 | 274.2 | 27.6 | 28.6 | 250.6 | 263.3 |  | 0.000 | 1.000 | 0.000 | 33.0 |
| S | cyclic | revoke_user_document | rebac_cte | 300 | 0 | 0.405 | 0.654 | 1.162 | 0.399 | 0.415 | 0.628 | 0.714 |  | 0.000 | 1.000 |  |  |
| S | cyclic | revoke_user_document | rebac_closure | 300 | 0 | 12.1 | 34.3 | 47.6 | 11.8 | 12.6 | 33.0 | 35.4 |  | 0.000 | 1.000 | 0.000 | 0.480 |
| S | cyclic | revoke_user_document | rbac | 300 | 0 | 21.9 | 29.9 | 50.4 | 21.7 | 22.2 | 29.0 | 30.0 |  | 0.000 | 1.000 | 0.000 | 1.470 |
| S | diamond_heavy | add_member | rebac_cte | 300 | 0 | 0.428 | 0.657 | 1.679 | 0.367 | 0.508 | 0.564 | 0.659 |  | 1.000 | 0.000 |  |  |
| S | diamond_heavy | add_member | rebac_closure | 300 | 0 | 11.7 | 17.5 | 21.0 | 11.6 | 11.7 | 16.2 | 17.9 |  | 1.000 | 0.000 | 1.990 | 0.000 |
| S | diamond_heavy | add_member | rbac | 300 | 0 | 15.9 | 21.3 | 23.8 | 15.5 | 16.2 | 20.7 | 21.7 |  | 1.000 | 0.000 | 0.830 | 0.000 |
| S | diamond_heavy | grant_group_folder | rebac_cte | 300 | 0 | 0.436 | 0.732 | 1.204 | 0.370 | 0.525 | 0.577 | 0.776 |  | 1.000 | 0.000 |  |  |
| S | diamond_heavy | grant_group_folder | rebac_closure | 300 | 0 | 3.769 | 28.0 | 50.9 | 3.654 | 4.038 | 25.6 | 32.2 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | diamond_heavy | grant_group_folder | rbac | 300 | 0 | 2.458 | 37.2 | 41.7 | 2.288 | 2.723 | 35.1 | 38.7 |  | 1.000 | 0.000 | 17.3 | 0.000 |
| S | diamond_heavy | grant_user_document | rebac_cte | 300 | 0 | 0.439 | 0.741 | 3.049 | 0.387 | 0.492 | 0.653 | 0.892 |  | 1.000 | 0.000 |  |  |
| S | diamond_heavy | grant_user_document | rebac_closure | 300 | 0 | 1.993 | 4.079 | 7.889 | 1.956 | 2.005 | 3.371 | 4.419 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | diamond_heavy | grant_user_document | rbac | 300 | 0 | 1.436 | 4.220 | 8.278 | 1.412 | 1.480 | 2.102 | 5.588 |  | 1.000 | 0.000 | 0.997 | 0.000 |
| S | diamond_heavy | move_document | rebac_cte | 300 | 0 | 0.564 | 0.864 | 2.348 | 0.487 | 0.627 | 0.809 | 0.884 |  | 1.000 | 1.000 |  |  |
| S | diamond_heavy | move_document | rebac_closure | 300 | 0 | 18.8 | 31.7 | 45.6 | 18.6 | 19.0 | 24.3 | 33.7 |  | 1.000 | 1.000 | 0.000 | 0.000 |
| S | diamond_heavy | move_document | rbac | 300 | 0 | 28.9 | 37.8 | 40.3 | 28.7 | 29.0 | 36.8 | 38.5 |  | 1.000 | 1.000 | 3.950 | 4.450 |
| S | diamond_heavy | remove_member | rebac_cte | 300 | 0 | 0.394 | 0.612 | 1.146 | 0.353 | 0.473 | 0.526 | 0.683 |  | 0.000 | 1.000 |  |  |
| S | diamond_heavy | remove_member | rebac_closure | 300 | 0 | 72.7 | 115.9 | 130.2 | 70.1 | 74.1 | 114.3 | 116.4 |  | 0.000 | 1.000 | 0.000 | 23.3 |
| S | diamond_heavy | remove_member | rbac | 300 | 0 | 41.0 | 49.9 | 52.2 | 40.8 | 42.2 | 48.9 | 50.5 |  | 0.000 | 1.000 | 0.000 | 1.230 |
| S | diamond_heavy | revoke_group_folder | rebac_cte | 300 | 0 | 0.399 | 0.675 | 1.089 | 0.335 | 0.474 | 0.517 | 0.730 |  | 0.000 | 1.000 |  |  |
| S | diamond_heavy | revoke_group_folder | rebac_closure | 300 | 0 | 25.7 | 126.8 | 492.5 | 24.9 | 26.7 | 121.8 | 131.6 |  | 0.000 | 1.000 | 0.000 | 113.2 |
| S | diamond_heavy | revoke_group_folder | rbac | 300 | 0 | 44.3 | 306.9 | 319.6 | 42.9 | 45.1 | 301.3 | 307.2 |  | 0.000 | 1.000 | 0.000 | 33.1 |
| S | diamond_heavy | revoke_user_document | rebac_cte | 300 | 0 | 0.425 | 0.604 | 0.832 | 0.357 | 0.478 | 0.573 | 0.663 |  | 0.000 | 1.000 |  |  |
| S | diamond_heavy | revoke_user_document | rebac_closure | 300 | 0 | 13.4 | 24.7 | 29.0 | 13.0 | 15.7 | 21.9 | 26.3 |  | 0.000 | 1.000 | 0.000 | 0.610 |
| S | diamond_heavy | revoke_user_document | rbac | 300 | 0 | 26.0 | 34.9 | 36.8 | 25.4 | 27.0 | 33.4 | 35.4 |  | 0.000 | 1.000 | 0.000 | 1.560 |
