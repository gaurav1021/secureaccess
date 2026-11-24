# Write latency and rows touched (the 'do' half of each pair)

derived rows: closure rows (B) or user_roles + role_permissions rows (C); A derives nothing.

| scale | shape | op_type | strategy | n_ok | not_ok | p50_ms | p95_ms | p99_ms | rep_p50_min | rep_p50_max | rep_p95_min | rep_p95_max | statuses | mean_tuples_inserted | mean_tuples_revoked | mean_derived_inserted | mean_derived_deleted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | add_member | rebac_cte | 300 | 0 | 0.219 | 0.372 | 0.520 | 0.210 | 0.226 | 0.300 | 0.473 |  | 1.000 | 0.000 |  |  |
| S | shallow_wide | add_member | rebac_closure | 300 | 0 | 1.999 | 3.341 | 4.504 | 1.955 | 2.096 | 3.019 | 3.475 |  | 1.000 | 0.000 | 23.0 | 0.000 |
| S | shallow_wide | add_member | rbac | 300 | 0 | 1.424 | 2.253 | 3.201 | 1.378 | 1.449 | 2.232 | 2.265 |  | 1.000 | 0.000 | 0.940 | 0.000 |
| S | shallow_wide | grant_group_folder | rebac_cte | 300 | 0 | 0.220 | 0.387 | 0.470 | 0.214 | 0.225 | 0.322 | 0.458 |  | 1.000 | 0.000 |  |  |
| S | shallow_wide | grant_group_folder | rebac_closure | 300 | 0 | 2.233 | 7.551 | 14.7 | 2.118 | 2.401 | 6.312 | 7.607 |  | 1.000 | 0.000 | 197.3 | 0.000 |
| S | shallow_wide | grant_group_folder | rbac | 300 | 0 | 1.110 | 1.706 | 3.321 | 1.092 | 1.118 | 1.509 | 1.819 |  | 1.000 | 0.000 | 8.140 | 0.000 |
| S | shallow_wide | grant_user_document | rebac_cte | 300 | 0 | 0.224 | 0.386 | 0.687 | 0.215 | 0.234 | 0.325 | 0.404 |  | 1.000 | 0.000 |  |  |
| S | shallow_wide | grant_user_document | rebac_closure | 300 | 0 | 1.294 | 2.889 | 4.971 | 1.255 | 1.369 | 2.115 | 3.049 |  | 1.000 | 0.000 | 0.850 | 0.000 |
| S | shallow_wide | grant_user_document | rbac | 300 | 0 | 0.962 | 1.820 | 8.824 | 0.938 | 0.975 | 1.688 | 1.859 |  | 1.000 | 0.000 | 1.057 | 0.000 |
| S | shallow_wide | move_document | rebac_cte | 300 | 0 | 0.276 | 0.471 | 0.776 | 0.266 | 0.296 | 0.386 | 0.522 |  | 1.000 | 1.000 |  |  |
| S | shallow_wide | move_document | rebac_closure | 300 | 0 | 7.030 | 16.7 | 22.2 | 6.453 | 8.047 | 11.7 | 20.1 |  | 1.000 | 1.000 | 23.0 | 24.1 |
| S | shallow_wide | move_document | rbac | 300 | 0 | 10.5 | 18.4 | 22.5 | 9.994 | 10.8 | 17.8 | 20.5 |  | 1.000 | 1.000 | 2.040 | 2.040 |
| S | shallow_wide | remove_member | rebac_cte | 300 | 0 | 0.205 | 0.339 | 0.621 | 0.196 | 0.211 | 0.305 | 0.414 |  | 0.000 | 1.000 |  |  |
| S | shallow_wide | remove_member | rebac_closure | 300 | 0 | 9.086 | 27.1 | 34.4 | 7.313 | 13.7 | 17.6 | 30.2 |  | 0.000 | 1.000 | 0.000 | 24.4 |
| S | shallow_wide | remove_member | rbac | 300 | 0 | 11.0 | 21.5 | 26.5 | 10.8 | 11.5 | 18.5 | 22.8 |  | 0.000 | 1.000 | 0.000 | 0.900 |
| S | shallow_wide | revoke_group_folder | rebac_cte | 300 | 0 | 0.203 | 0.331 | 0.476 | 0.195 | 0.211 | 0.282 | 0.363 |  | 0.000 | 1.000 |  |  |
| S | shallow_wide | revoke_group_folder | rebac_closure | 300 | 0 | 7.304 | 21.6 | 24.7 | 6.581 | 8.353 | 14.4 | 22.8 |  | 0.000 | 1.000 | 0.000 | 168.5 |
| S | shallow_wide | revoke_group_folder | rbac | 300 | 0 | 10.9 | 22.0 | 25.9 | 10.6 | 11.4 | 20.7 | 22.3 |  | 0.000 | 1.000 | 0.000 | 9.180 |
| S | shallow_wide | revoke_user_document | rebac_cte | 300 | 0 | 0.204 | 0.362 | 0.440 | 0.196 | 0.213 | 0.322 | 0.391 |  | 0.000 | 1.000 |  |  |
| S | shallow_wide | revoke_user_document | rebac_closure | 300 | 0 | 4.903 | 13.0 | 18.2 | 4.426 | 6.224 | 8.955 | 16.2 |  | 0.000 | 1.000 | 0.000 | 1.150 |
| S | shallow_wide | revoke_user_document | rbac | 300 | 0 | 9.703 | 20.6 | 23.1 | 9.331 | 10.2 | 19.8 | 20.7 |  | 0.000 | 1.000 | 0.000 | 1.340 |
| S | deep_narrow | add_member | rebac_cte | 300 | 0 | 0.243 | 0.453 | 0.601 | 0.218 | 0.307 | 0.325 | 0.547 |  | 1.000 | 0.000 |  |  |
| S | deep_narrow | add_member | rebac_closure | 300 | 0 | 6.336 | 15.5 | 18.1 | 6.177 | 6.740 | 14.8 | 15.8 |  | 1.000 | 0.000 | 14.0 | 0.000 |
| S | deep_narrow | add_member | rbac | 300 | 0 | 7.584 | 21.3 | 28.1 | 7.367 | 8.059 | 15.1 | 26.8 |  | 1.000 | 0.000 | 0.760 | 0.000 |
| S | deep_narrow | grant_group_folder | rebac_cte | 300 | 0 | 0.233 | 0.455 | 0.656 | 0.215 | 0.322 | 0.330 | 0.568 |  | 1.000 | 0.000 |  |  |
| S | deep_narrow | grant_group_folder | rebac_closure | 300 | 0 | 5.975 | 150.1 | 225.6 | 5.874 | 6.144 | 141.7 | 150.6 |  | 1.000 | 0.000 | 135.0 | 0.000 |
| S | deep_narrow | grant_group_folder | rbac | 300 | 0 | 2.497 | 18.6 | 29.5 | 2.097 | 3.223 | 13.4 | 23.2 |  | 1.000 | 0.000 | 44.7 | 0.000 |
| S | deep_narrow | grant_user_document | rebac_cte | 300 | 0 | 0.241 | 0.463 | 0.758 | 0.217 | 0.314 | 0.349 | 0.652 |  | 1.000 | 0.000 |  |  |
| S | deep_narrow | grant_user_document | rebac_closure | 300 | 0 | 1.448 | 3.173 | 4.996 | 1.430 | 1.461 | 3.133 | 3.199 |  | 1.000 | 0.000 | 0.040 | 0.000 |
| S | deep_narrow | grant_user_document | rbac | 300 | 0 | 1.079 | 5.124 | 8.844 | 1.036 | 1.471 | 1.952 | 6.990 |  | 1.000 | 0.000 | 1.023 | 0.000 |
| S | deep_narrow | move_document | rebac_cte | 300 | 0 | 0.298 | 0.562 | 1.100 | 0.270 | 0.401 | 0.440 | 0.702 |  | 1.000 | 1.000 |  |  |
| S | deep_narrow | move_document | rebac_closure | 300 | 0 | 12.4 | 25.0 | 34.9 | 12.3 | 12.7 | 24.8 | 26.1 |  | 1.000 | 1.000 | 6.330 | 6.110 |
| S | deep_narrow | move_document | rbac | 300 | 0 | 15.0 | 33.6 | 40.0 | 14.1 | 20.4 | 24.6 | 39.6 |  | 1.000 | 1.000 | 5.450 | 6.590 |
| S | deep_narrow | remove_member | rebac_cte | 300 | 0 | 0.219 | 0.420 | 0.545 | 0.200 | 0.296 | 0.286 | 0.516 |  | 0.000 | 1.000 |  |  |
| S | deep_narrow | remove_member | rebac_closure | 300 | 0 | 42.6 | 86.9 | 98.1 | 41.7 | 44.9 | 81.4 | 88.0 |  | 0.000 | 1.000 | 0.000 | 48.1 |
| S | deep_narrow | remove_member | rbac | 300 | 0 | 21.6 | 36.6 | 39.3 | 20.1 | 23.3 | 29.5 | 39.2 |  | 0.000 | 1.000 | 0.000 | 1.690 |
| S | deep_narrow | revoke_group_folder | rebac_cte | 300 | 0 | 0.218 | 0.426 | 0.642 | 0.200 | 0.300 | 0.327 | 0.600 |  | 0.000 | 1.000 |  |  |
| S | deep_narrow | revoke_group_folder | rebac_closure | 300 | 0 | 22.8 | 124.4 | 354.7 | 20.9 | 23.8 | 106.9 | 124.8 |  | 0.000 | 1.000 | 0.000 | 66.9 |
| S | deep_narrow | revoke_group_folder | rbac | 300 | 0 | 24.4 | 105.9 | 133.2 | 23.1 | 25.1 | 104.1 | 118.4 |  | 0.000 | 1.000 | 0.000 | 27.4 |
| S | deep_narrow | revoke_user_document | rebac_cte | 300 | 0 | 0.215 | 0.412 | 0.542 | 0.198 | 0.285 | 0.317 | 0.499 |  | 0.000 | 1.000 |  |  |
| S | deep_narrow | revoke_user_document | rebac_closure | 300 | 0 | 5.012 | 11.6 | 17.4 | 4.944 | 5.123 | 11.2 | 11.9 |  | 0.000 | 1.000 | 0.000 | 0.490 |
| S | deep_narrow | revoke_user_document | rbac | 300 | 0 | 11.3 | 25.9 | 34.4 | 9.763 | 13.4 | 19.4 | 33.7 |  | 0.000 | 1.000 | 0.000 | 1.340 |
| S | cyclic | add_member | rebac_cte | 300 | 0 | 0.224 | 0.346 | 0.496 | 0.216 | 0.232 | 0.344 | 0.347 |  | 1.000 | 0.000 |  |  |
| S | cyclic | add_member | rebac_closure | 300 | 0 | 5.875 | 14.9 | 17.3 | 5.832 | 5.984 | 13.4 | 15.4 |  | 1.000 | 0.000 | 1.800 | 0.000 |
| S | cyclic | add_member | rbac | 300 | 0 | 8.196 | 17.7 | 19.8 | 7.605 | 9.047 | 17.1 | 18.3 |  | 1.000 | 0.000 | 0.810 | 0.000 |
| S | cyclic | grant_group_folder | rebac_cte | 300 | 0 | 0.225 | 0.355 | 0.433 | 0.216 | 0.231 | 0.338 | 0.385 |  | 1.000 | 0.000 |  |  |
| S | cyclic | grant_group_folder | rebac_closure | 300 | 0 | 2.699 | 34.6 | 128.4 | 2.551 | 2.930 | 24.9 | 37.6 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | cyclic | grant_group_folder | rbac | 300 | 0 | 1.242 | 15.0 | 24.5 | 1.142 | 1.431 | 7.545 | 15.1 |  | 1.000 | 0.000 | 25.3 | 0.000 |
| S | cyclic | grant_user_document | rebac_cte | 300 | 0 | 0.225 | 0.353 | 0.585 | 0.215 | 0.234 | 0.340 | 0.374 |  | 1.000 | 0.000 |  |  |
| S | cyclic | grant_user_document | rebac_closure | 300 | 0 | 1.444 | 3.039 | 5.046 | 1.347 | 1.556 | 2.753 | 3.158 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | cyclic | grant_user_document | rbac | 300 | 0 | 1.117 | 2.595 | 8.732 | 1.061 | 1.289 | 1.922 | 3.762 |  | 1.000 | 0.000 | 1.050 | 0.000 |
| S | cyclic | move_document | rebac_cte | 300 | 0 | 0.282 | 0.444 | 0.614 | 0.274 | 0.288 | 0.420 | 0.461 |  | 1.000 | 1.000 |  |  |
| S | cyclic | move_document | rebac_closure | 300 | 0 | 12.1 | 29.5 | 38.6 | 11.0 | 13.0 | 27.1 | 31.4 |  | 1.000 | 1.000 | 0.000 | 0.000 |
| S | cyclic | move_document | rbac | 300 | 0 | 16.2 | 27.7 | 36.2 | 13.9 | 18.0 | 24.9 | 30.4 |  | 1.000 | 1.000 | 1.870 | 1.870 |
| S | cyclic | remove_member | rebac_cte | 300 | 0 | 0.210 | 0.329 | 0.429 | 0.200 | 0.215 | 0.312 | 0.373 |  | 0.000 | 1.000 |  |  |
| S | cyclic | remove_member | rebac_closure | 300 | 0 | 54.8 | 92.4 | 103.7 | 54.0 | 56.7 | 87.5 | 93.0 |  | 0.000 | 1.000 | 0.000 | 24.8 |
| S | cyclic | remove_member | rbac | 300 | 0 | 22.4 | 35.9 | 40.5 | 18.5 | 24.3 | 33.3 | 38.6 |  | 0.000 | 1.000 | 0.000 | 1.130 |
| S | cyclic | revoke_group_folder | rebac_cte | 300 | 0 | 0.204 | 0.327 | 0.393 | 0.200 | 0.209 | 0.313 | 0.335 |  | 0.000 | 1.000 |  |  |
| S | cyclic | revoke_group_folder | rebac_closure | 300 | 0 | 13.0 | 75.4 | 448.5 | 11.3 | 15.1 | 69.7 | 80.1 |  | 0.000 | 1.000 | 0.000 | 396.2 |
| S | cyclic | revoke_group_folder | rbac | 300 | 0 | 13.8 | 77.2 | 107.9 | 12.0 | 15.6 | 63.3 | 90.5 |  | 0.000 | 1.000 | 0.000 | 33.0 |
| S | cyclic | revoke_user_document | rebac_cte | 300 | 0 | 0.206 | 0.330 | 0.380 | 0.197 | 0.212 | 0.315 | 0.330 |  | 0.000 | 1.000 |  |  |
| S | cyclic | revoke_user_document | rebac_closure | 300 | 0 | 5.018 | 23.3 | 30.9 | 4.884 | 5.300 | 20.7 | 28.2 |  | 0.000 | 1.000 | 0.000 | 0.480 |
| S | cyclic | revoke_user_document | rbac | 300 | 0 | 11.4 | 21.7 | 24.7 | 9.506 | 13.6 | 17.4 | 22.6 |  | 0.000 | 1.000 | 0.000 | 1.470 |
| S | diamond_heavy | add_member | rebac_cte | 300 | 0 | 0.231 | 0.344 | 0.492 | 0.215 | 0.236 | 0.325 | 0.357 |  | 1.000 | 0.000 |  |  |
| S | diamond_heavy | add_member | rebac_closure | 300 | 0 | 4.842 | 10.9 | 13.6 | 4.822 | 4.847 | 9.371 | 11.0 |  | 1.000 | 0.000 | 1.990 | 0.000 |
| S | diamond_heavy | add_member | rbac | 300 | 0 | 6.623 | 13.7 | 16.7 | 6.159 | 7.348 | 12.1 | 15.5 |  | 1.000 | 0.000 | 0.830 | 0.000 |
| S | diamond_heavy | grant_group_folder | rebac_cte | 300 | 0 | 0.230 | 0.331 | 0.426 | 0.217 | 0.241 | 0.286 | 0.398 |  | 1.000 | 0.000 |  |  |
| S | diamond_heavy | grant_group_folder | rebac_closure | 300 | 0 | 2.155 | 13.2 | 29.1 | 2.061 | 2.247 | 12.0 | 14.3 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | diamond_heavy | grant_group_folder | rbac | 300 | 0 | 1.325 | 13.4 | 23.7 | 1.247 | 1.494 | 12.9 | 19.4 |  | 1.000 | 0.000 | 17.3 | 0.000 |
| S | diamond_heavy | grant_user_document | rebac_cte | 300 | 0 | 0.235 | 0.368 | 0.639 | 0.220 | 0.245 | 0.330 | 0.374 |  | 1.000 | 0.000 |  |  |
| S | diamond_heavy | grant_user_document | rebac_closure | 300 | 0 | 1.420 | 3.138 | 4.999 | 1.380 | 1.438 | 2.913 | 3.274 |  | 1.000 | 0.000 | 0.000 | 0.000 |
| S | diamond_heavy | grant_user_document | rbac | 300 | 0 | 1.053 | 2.260 | 7.191 | 1.014 | 1.238 | 1.851 | 3.316 |  | 1.000 | 0.000 | 0.997 | 0.000 |
| S | diamond_heavy | move_document | rebac_cte | 300 | 0 | 0.291 | 0.441 | 0.629 | 0.283 | 0.297 | 0.401 | 0.511 |  | 1.000 | 1.000 |  |  |
| S | diamond_heavy | move_document | rebac_closure | 300 | 0 | 11.6 | 21.8 | 29.3 | 11.1 | 12.4 | 20.2 | 22.6 |  | 1.000 | 1.000 | 0.000 | 0.000 |
| S | diamond_heavy | move_document | rbac | 300 | 0 | 14.2 | 26.3 | 27.7 | 13.2 | 15.2 | 26.2 | 26.8 |  | 1.000 | 1.000 | 3.950 | 4.450 |
| S | diamond_heavy | remove_member | rebac_cte | 300 | 0 | 0.216 | 0.327 | 0.394 | 0.201 | 0.224 | 0.303 | 0.345 |  | 0.000 | 1.000 |  |  |
| S | diamond_heavy | remove_member | rebac_closure | 300 | 0 | 37.1 | 65.3 | 79.4 | 36.2 | 38.5 | 63.1 | 68.1 |  | 0.000 | 1.000 | 0.000 | 23.3 |
| S | diamond_heavy | remove_member | rbac | 300 | 0 | 18.1 | 32.3 | 35.5 | 16.6 | 20.3 | 30.5 | 32.6 |  | 0.000 | 1.000 | 0.000 | 1.230 |
| S | diamond_heavy | revoke_group_folder | rebac_cte | 300 | 0 | 0.214 | 0.344 | 0.480 | 0.199 | 0.222 | 0.282 | 0.363 |  | 0.000 | 1.000 |  |  |
| S | diamond_heavy | revoke_group_folder | rebac_closure | 300 | 0 | 15.1 | 73.6 | 234.5 | 13.9 | 15.9 | 64.2 | 73.6 |  | 0.000 | 1.000 | 0.000 | 113.2 |
| S | diamond_heavy | revoke_group_folder | rbac | 300 | 0 | 19.2 | 69.7 | 97.5 | 18.8 | 19.7 | 62.6 | 73.1 |  | 0.000 | 1.000 | 0.000 | 33.1 |
| S | diamond_heavy | revoke_user_document | rebac_cte | 300 | 0 | 0.215 | 0.319 | 0.407 | 0.201 | 0.225 | 0.302 | 0.330 |  | 0.000 | 1.000 |  |  |
| S | diamond_heavy | revoke_user_document | rebac_closure | 300 | 0 | 4.978 | 12.1 | 16.1 | 4.912 | 5.092 | 9.816 | 12.9 |  | 0.000 | 1.000 | 0.000 | 0.610 |
| S | diamond_heavy | revoke_user_document | rbac | 300 | 0 | 10.9 | 21.0 | 23.3 | 10.5 | 12.1 | 19.2 | 22.4 |  | 0.000 | 1.000 | 0.000 | 1.560 |
