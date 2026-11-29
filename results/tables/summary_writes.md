# Summary: write latency per strategy (ms), the 'do' half of each pair

p50 over completed writes of all repetitions. *_mean_derived_rows: mean closure rows (B) or user_roles + role_permissions rows (C) inserted plus deleted per completed write. *_not_ok: timeouts.
*_n_ok: completed writes; *_over_limit: completed writes whose client-side time exceeded the profile's statement_timeout (labelled over_limit; see over_limit.md). The timeout bounds statement execution in the server; work done at commit is not covered by it.

| scale | shape | op_type | A_p50_ms | B_p50_ms | C_p50_ms | B_over_A_p50 | C_over_A_p50 | B_mean_derived_rows | C_mean_derived_rows | B_not_ok | C_not_ok | A_n_ok | A_over_limit | B_n_ok | B_over_limit | C_n_ok | C_over_limit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | add_member | 0.326 | 3.277 | 2.636 | 10.0 | 8.082 | 23.0 | 0.940 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | shallow_wide | grant_group_folder | 0.328 | 3.907 | 2.163 | 11.9 | 6.593 | 197.3 | 8.140 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | shallow_wide | grant_user_document | 0.339 | 2.016 | 1.646 | 5.948 | 4.856 | 0.850 | 1.057 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | shallow_wide | move_document | 0.401 | 15.8 | 22.3 | 39.5 | 55.7 | 47.1 | 4.080 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | shallow_wide | remove_member | 0.309 | 22.4 | 22.8 | 72.6 | 74.0 | 24.4 | 0.900 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | shallow_wide | revoke_group_folder | 0.294 | 14.7 | 22.6 | 49.8 | 76.7 | 168.5 | 9.180 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | shallow_wide | revoke_user_document | 0.310 | 11.8 | 20.8 | 37.9 | 67.2 | 1.150 | 1.340 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | deep_narrow | add_member | 0.299 | 13.4 | 17.8 | 44.7 | 59.4 | 14.0 | 0.760 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | deep_narrow | grant_group_folder | 0.319 | 15.1 | 4.208 | 47.3 | 13.2 | 135.0 | 44.7 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | deep_narrow | grant_user_document | 0.317 | 2.768 | 1.816 | 8.731 | 5.727 | 0.040 | 1.023 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | deep_narrow | move_document | 0.394 | 23.5 | 23.5 | 59.6 | 59.5 | 12.4 | 12.0 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | deep_narrow | remove_member | 0.287 | 76.3 | 33.2 | 265.9 | 115.6 | 48.1 | 1.690 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | deep_narrow | revoke_group_folder | 0.291 | 39.9 | 35.7 | 137.4 | 122.8 | 66.9 | 27.4 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | deep_narrow | revoke_user_document | 0.301 | 14.0 | 20.3 | 46.5 | 67.4 | 0.490 | 1.340 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | cyclic | add_member | 0.313 | 15.3 | 19.3 | 49.0 | 61.6 | 1.800 | 0.810 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | cyclic | grant_group_folder | 0.314 | 5.036 | 2.522 | 16.0 | 8.031 | 0.000 | 25.3 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | cyclic | grant_user_document | 0.314 | 2.688 | 1.690 | 8.567 | 5.387 | 0.000 | 1.050 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | cyclic | move_document | 0.383 | 23.6 | 22.5 | 61.7 | 58.7 | 0.000 | 3.740 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | cyclic | remove_member | 0.289 | 103.3 | 33.4 | 357.1 | 115.6 | 24.8 | 1.130 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | cyclic | revoke_group_folder | 0.290 | 23.4 | 22.9 | 80.6 | 78.8 | 396.2 | 33.0 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | cyclic | revoke_user_document | 0.291 | 14.4 | 19.5 | 49.6 | 67.1 | 0.480 | 1.470 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | diamond_heavy | add_member | 0.316 | 12.1 | 15.2 | 38.4 | 48.0 | 1.990 | 0.830 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | diamond_heavy | grant_group_folder | 0.319 | 4.604 | 2.758 | 14.4 | 8.639 | 0.000 | 17.3 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | diamond_heavy | grant_user_document | 0.319 | 2.836 | 1.825 | 8.887 | 5.720 | 0.000 | 0.997 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | diamond_heavy | move_document | 0.380 | 22.2 | 22.7 | 58.5 | 59.9 | 0.000 | 8.400 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | diamond_heavy | remove_member | 0.300 | 60.9 | 28.9 | 203.0 | 96.5 | 23.3 | 1.230 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | diamond_heavy | revoke_group_folder | 0.299 | 22.8 | 27.6 | 76.2 | 92.2 | 113.2 | 33.1 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| S | diamond_heavy | revoke_user_document | 0.300 | 14.0 | 19.8 | 46.7 | 66.2 | 0.610 | 1.560 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | shallow_wide | add_member | 0.349 | 8.413 | 9.891 | 24.1 | 28.3 | 116.2 | 1.220 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | shallow_wide | grant_group_folder | 0.347 | 5.271 | 2.154 | 15.2 | 6.200 | 415.1 | 18.0 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | shallow_wide | grant_user_document | 0.358 | 2.929 | 1.628 | 8.174 | 4.544 | 0.870 | 1.097 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | shallow_wide | move_document | 0.421 | 21.1 | 23.6 | 50.0 | 56.0 | 322.4 | 6.530 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | shallow_wide | remove_member | 0.330 | 142.8 | 27.6 | 433.0 | 83.8 | 168.4 | 1.460 | 2 | 0 | 300 | 0 | 298 | 4 | 300 | 0 |
| M | shallow_wide | revoke_group_folder | 0.328 | 19.7 | 21.3 | 60.1 | 65.0 | 335.0 | 8.390 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | shallow_wide | revoke_user_document | 0.327 | 13.4 | 19.3 | 41.0 | 59.1 | 1.320 | 1.380 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | deep_narrow | add_member | 0.327 | 27.0 | 29.0 | 82.5 | 88.4 | 395.8 | 3.890 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | deep_narrow | grant_group_folder | 0.330 | 19.6 | 2.874 | 59.3 | 8.703 | 2,541 | 66.5 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | deep_narrow | grant_user_document | 0.335 | 3.207 | 1.779 | 9.561 | 5.303 | 0.690 | 1.050 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | deep_narrow | move_document | 0.400 | 44.9 | 30.9 | 112.3 | 77.3 | 622.5 | 29.4 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | deep_narrow | remove_member | 0.309 | 188.1 | 42.7 | 608.4 | 137.9 | 551.5 | 4.590 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | deep_narrow | revoke_group_folder | 0.307 | 43.8 | 33.1 | 143.0 | 107.9 | 3,104 | 55.3 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | deep_narrow | revoke_user_document | 0.312 | 14.5 | 21.4 | 46.6 | 68.4 | 1.030 | 1.370 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | cyclic | add_member | 1.463 | 116.9 | 176.3 | 79.9 | 120.5 | 23.2 | 0.800 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | cyclic | grant_group_folder | 1.450 | 8.998 | 3.525 | 6.205 | 2.431 | 1,740 | 38.5 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | cyclic | grant_user_document | 1.458 | 5.179 | 2.420 | 3.552 | 1.660 | 0.180 | 1.087 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | cyclic | move_document | 1.761 | 118.9 | 44.4 | 67.5 | 25.2 | 600.9 | 12.1 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | cyclic | remove_member | 1.358 | 1,113 | 616.2 | 819.7 | 453.9 | 21.7 | 0.800 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | cyclic | revoke_group_folder | 1.328 | 121.5 | 39.0 | 91.5 | 29.4 | 5,537 | 33.3 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | cyclic | revoke_user_document | 1.343 | 19.7 | 26.7 | 14.7 | 19.9 | 0.720 | 1.390 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | diamond_heavy | add_member | 0.333 | 12.9 | 13.4 | 38.7 | 40.2 | 245.7 | 2.530 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | diamond_heavy | grant_group_folder | 0.334 | 6.815 | 3.435 | 20.4 | 10.3 | 1,446 | 24.4 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | diamond_heavy | grant_user_document | 0.333 | 2.917 | 2.509 | 8.772 | 7.545 | 0.740 | 1.073 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | diamond_heavy | move_document | 0.404 | 30.3 | 51.4 | 75.1 | 127.3 | 479.8 | 20.2 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | diamond_heavy | remove_member | 0.306 | 150.2 | 45.3 | 491.0 | 148.1 | 356.8 | 3.200 | 3 | 0 | 300 | 0 | 297 | 0 | 300 | 0 |
| M | diamond_heavy | revoke_group_folder | 0.313 | 30.6 | 29.2 | 97.9 | 93.4 | 2,002 | 67.6 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| M | diamond_heavy | revoke_user_document | 0.311 | 14.5 | 20.9 | 46.8 | 67.4 | 1.110 | 1.350 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | shallow_wide | add_member | 0.339 | 6.764 | 4.372 | 19.9 | 12.9 | 161.1 | 1.930 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | shallow_wide | grant_group_folder | 0.337 | 6.134 | 2.352 | 18.2 | 6.978 | 246.3 | 13.4 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | shallow_wide | grant_user_document | 0.361 | 2.783 | 1.703 | 7.700 | 4.712 | 0.990 | 1.073 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | shallow_wide | move_document | 0.441 | 20.4 | 26.3 | 46.2 | 59.6 | 222.7 | 8.490 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | shallow_wide | remove_member | 0.328 | 51.8 | 25.7 | 158.3 | 78.4 | 149.2 | 2.040 | 1 | 0 | 300 | 0 | 299 | 4 | 300 | 0 |
| L | shallow_wide | revoke_group_folder | 0.309 | 18.6 | 22.8 | 60.2 | 73.7 | 477.3 | 20.7 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | shallow_wide | revoke_user_document | 0.323 | 13.8 | 20.3 | 42.7 | 62.7 | 1.290 | 1.290 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | deep_narrow | add_member | 0.331 | 59.7 | 39.6 | 180.5 | 119.6 | 987.8 | 4.600 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | deep_narrow | grant_group_folder | 0.328 | 32.7 | 3.452 | 99.7 | 10.5 | 3,268 | 72.1 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | deep_narrow | grant_user_document | 0.352 | 3.157 | 1.877 | 8.970 | 5.332 | 0.940 | 1.087 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | deep_narrow | move_document | 0.427 | 78.9 | 51.6 | 184.6 | 120.7 | 1,520 | 33.8 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | deep_narrow | remove_member | 0.304 | 195.4 | 48.6 | 642.5 | 159.7 | 1,005 | 4.230 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | deep_narrow | revoke_group_folder | 0.300 | 56.3 | 38.2 | 187.8 | 127.5 | 3,389 | 58.5 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | deep_narrow | revoke_user_document | 0.305 | 13.3 | 25.0 | 43.4 | 81.9 | 1.570 | 1.600 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | cyclic | add_member | 0.415 |  | 1,529 |  | 3,683 |  | 22.9 |  | 0 | 300 | 0 |  |  | 300 | 0 |
| L | cyclic | grant_group_folder | 0.403 |  | 5.351 |  | 13.3 |  | 42.4 |  | 0 | 300 | 0 |  |  | 300 | 0 |
| L | cyclic | grant_user_document | 0.422 |  | 4.318 |  | 10.2 |  | 1.080 |  | 0 | 300 | 0 |  |  | 300 | 0 |
| L | cyclic | move_document | 0.529 |  | 141.8 |  | 267.9 |  | 17.2 |  | 0 | 300 | 0 |  |  | 300 | 0 |
| L | cyclic | remove_member | 0.362 |  | 32,407 |  | 89,559 |  | 101.6 |  | 2 | 300 | 0 |  |  | 298 | 217 |
| L | cyclic | revoke_group_folder | 0.353 |  | 50.4 |  | 142.6 |  | 47.7 |  | 0 | 300 | 0 |  |  | 300 | 0 |
| L | cyclic | revoke_user_document | 0.373 |  | 24.3 |  | 65.3 |  | 1.390 |  | 0 | 300 | 0 |  |  | 300 | 0 |
| L | diamond_heavy | add_member | 0.346 | 48.6 | 50.3 | 140.5 | 145.2 | 1,040 | 5.550 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | diamond_heavy | grant_group_folder | 0.349 | 13.7 | 3.670 | 39.1 | 10.5 | 2,278 | 69.9 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | diamond_heavy | grant_user_document | 0.362 | 3.780 | 2.119 | 10.4 | 5.858 | 0.900 | 1.057 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | diamond_heavy | move_document | 0.447 | 73.4 | 181.6 | 164.2 | 406.0 | 1,728 | 38.9 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| L | diamond_heavy | remove_member | 0.327 | 168.5 | 111.4 | 515.9 | 340.9 | 938.5 | 6.130 | 0 | 0 | 300 | 0 | 300 | 6 | 300 | 0 |
| L | diamond_heavy | revoke_group_folder | 0.320 | 48.3 | 41.1 | 151.2 | 128.5 | 4,014 | 104.4 | 3 | 0 | 300 | 0 | 297 | 0 | 300 | 0 |
| L | diamond_heavy | revoke_user_document | 0.328 | 15.2 | 25.1 | 46.3 | 76.6 | 1.300 | 1.330 | 0 | 0 | 300 | 0 | 300 | 0 | 300 | 0 |
| XL | shallow_wide | add_member | 0.421 | 3.846 | 2.731 | 9.143 | 6.494 | 127.7 | 2.000 | 0 | 0 | 75 | 0 | 75 | 0 | 75 | 0 |
| XL | shallow_wide | grant_group_folder | 0.418 | 3.662 | 1.507 | 8.764 | 3.607 | 284.5 | 8.320 | 0 | 0 | 75 | 0 | 75 | 0 | 75 | 0 |
| XL | shallow_wide | grant_user_document | 0.425 | 1.602 | 1.397 | 3.769 | 3.286 | 1.000 | 1.120 | 0 | 0 | 75 | 0 | 75 | 0 | 75 | 0 |
| XL | shallow_wide | move_document | 0.545 | 9.278 | 14.1 | 17.0 | 25.9 | 100.2 | 8.160 | 0 | 0 | 75 | 0 | 75 | 0 | 75 | 0 |
| XL | shallow_wide | remove_member | 0.377 | 22.7 | 18.1 | 60.3 | 48.0 | 127.0 | 2.040 | 0 | 0 | 75 | 0 | 75 | 0 | 75 | 0 |
| XL | shallow_wide | revoke_group_folder | 0.374 | 7.384 | 14.0 | 19.7 | 37.4 | 887.7 | 26.3 | 0 | 0 | 75 | 0 | 75 | 0 | 75 | 0 |
| XL | shallow_wide | revoke_user_document | 0.364 | 5.308 | 12.4 | 14.6 | 34.1 | 1.360 | 1.360 | 0 | 0 | 75 | 0 | 75 | 0 | 75 | 0 |
| XL | deep_narrow | add_member | 0.430 |  | 34.0 |  | 79.1 |  | 4.120 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | deep_narrow | grant_group_folder | 0.438 |  | 4.761 |  | 10.9 |  | 47.0 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | deep_narrow | grant_user_document | 0.441 |  | 1.860 |  | 4.218 |  | 1.080 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | deep_narrow | move_document | 0.530 |  | 27.7 |  | 52.2 |  | 32.7 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | deep_narrow | remove_member | 0.374 |  | 44.5 |  | 118.7 |  | 4.720 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | deep_narrow | revoke_group_folder | 0.370 |  | 34.5 |  | 93.1 |  | 54.2 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | deep_narrow | revoke_user_document | 0.392 |  | 20.5 |  | 52.2 |  | 1.360 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | cyclic | add_member | 0.427 |  |  |  |  |  |  |  |  | 75 | 0 |  |  |  |  |
| XL | cyclic | grant_group_folder | 0.436 |  |  |  |  |  |  |  |  | 75 | 0 |  |  |  |  |
| XL | cyclic | grant_user_document | 0.446 |  |  |  |  |  |  |  |  | 75 | 0 |  |  |  |  |
| XL | cyclic | move_document | 0.554 |  |  |  |  |  |  |  |  | 75 | 0 |  |  |  |  |
| XL | cyclic | remove_member | 0.354 |  |  |  |  |  |  |  |  | 75 | 0 |  |  |  |  |
| XL | cyclic | revoke_group_folder | 0.374 |  |  |  |  |  |  |  |  | 75 | 0 |  |  |  |  |
| XL | cyclic | revoke_user_document | 0.396 |  |  |  |  |  |  |  |  | 75 | 0 |  |  |  |  |
| XL | diamond_heavy | add_member | 0.410 |  | 63.5 |  | 155.1 |  | 7.080 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | diamond_heavy | grant_group_folder | 0.352 |  | 3.048 |  | 8.652 |  | 24.2 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | diamond_heavy | grant_user_document | 0.388 |  | 3.021 |  | 7.791 |  | 1.067 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | diamond_heavy | move_document | 0.466 |  | 34.0 |  | 72.9 |  | 42.8 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | diamond_heavy | remove_member | 0.357 |  | 148.3 |  | 415.2 |  | 7.520 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | diamond_heavy | revoke_group_folder | 0.319 |  | 36.8 |  | 115.2 |  | 26.6 |  | 0 | 75 | 0 |  |  | 75 | 0 |
| XL | diamond_heavy | revoke_user_document | 0.345 |  | 22.6 |  | 65.5 |  | 1.440 |  | 0 | 75 | 0 |  |  | 75 | 0 |
