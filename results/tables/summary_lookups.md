# Summary: lookup and expand latency per strategy (ms)

Percentiles over completed operations. A_not_ok: depth_limit, timeout or skipped_after_timeouts.
mean_result_size: mean number of objects (lookup) or users (expand) returned, over completed operations.

| op | scale | shape | A_p50_ms | B_p50_ms | C_p50_ms | A_p99_ms | B_p99_ms | C_p99_ms | A_over_B_p50 | A_over_C_p50 | A_not_ok | mean_result_size |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| expand | S | shallow_wide | 2.005 | 0.190 | 0.222 | 9.612 | 0.535 | 0.949 | 10.6 | 9.036 | 0 | 29.7 |
| expand | S | deep_narrow | 3.678 | 0.468 | 0.547 | 7.723 | 1.246 | 2.096 | 7.862 | 6.728 | 0 | 139.7 |
| expand | S | cyclic | 15.9 | 0.777 | 0.795 | 30.1 | 1.588 | 2.087 | 20.4 | 20.0 | 0 | 150.0 |
| expand | S | diamond_heavy | 4.717 | 0.763 | 0.865 | 8.720 | 1.565 | 1.932 | 6.178 | 5.451 | 0 | 150.0 |
| expand | M | shallow_wide | 3.176 | 0.508 | 0.529 | 12.7 | 5.339 | 5.423 | 6.255 | 6.002 | 0 | 202.9 |
| expand | M | deep_narrow | 6.683 | 2.079 | 2.348 | 13.4 | 4.775 | 5.309 | 3.215 | 2.846 | 0 | 496.1 |
| expand | M | cyclic | 125.9 | 5.534 | 6.096 | 157.5 | 8.512 | 9.052 | 22.8 | 20.7 | 0 | 1,117 |
| expand | M | diamond_heavy | 5.535 | 1.633 | 1.828 | 12.7 | 5.073 | 5.407 | 3.390 | 3.027 | 0 | 381.5 |
| expand | L | shallow_wide | 2.339 | 0.328 | 0.405 | 7.771 | 3.973 | 4.632 | 7.134 | 5.769 | 0 | 73.3 |
| expand | L | deep_narrow | 8.325 | 3.112 | 3.485 | 23.9 | 10.8 | 11.8 | 2.675 | 2.389 | 0 | 812.9 |
| expand | L | cyclic | 1,133 |  | 72.3 | 1,783 |  | 115.8 |  | 15.7 | 0 | 10,153 |
| expand | L | diamond_heavy | 7.769 | 2.876 | 2.791 | 39.3 | 19.5 | 20.5 | 2.701 | 2.784 | 0 | 912.9 |
| expand | XL | shallow_wide | 3.100 | 0.604 | 0.592 | 5.705 | 1.533 | 2.289 | 5.129 | 5.235 | 0 | 48.5 |
| expand | XL | deep_narrow | 8.384 |  | 2.871 | 19.4 |  | 10.9 |  | 2.920 | 0 | 695.8 |
| expand | XL | cyclic | 8.053 |  |  | 12,405 |  |  |  |  | 60 | 29,442 |
| expand | XL | diamond_heavy | 5.510 |  | 2.513 | 77.6 |  | 39.9 |  | 2.193 | 0 | 2,527 |
| lookup | S | shallow_wide | 3.267 | 0.277 | 0.327 | 12.1 | 0.881 | 1.199 | 11.8 | 9.993 | 0 | 58.3 |
| lookup | S | deep_narrow | 44.4 | 0.867 | 1.105 | 79.0 | 2.916 | 3.436 | 51.3 | 40.2 | 0 | 275.8 |
| lookup | S | cyclic | 258.4 | 1.290 | 1.563 | 436.6 | 2.659 | 2.613 | 200.4 | 165.3 | 0 | 282.3 |
| lookup | S | diamond_heavy | 26.4 | 1.107 | 1.335 | 45.1 | 1.663 | 2.422 | 23.8 | 19.8 | 0 | 195.4 |
| lookup | M | shallow_wide | 18.5 | 1.874 | 2.974 | 37.6 | 3.960 | 6.247 | 9.858 | 6.213 | 0 | 363.4 |
| lookup | M | deep_narrow | 49.5 | 3.980 | 6.128 | 123.3 | 8.449 | 12.5 | 12.4 | 8.073 | 0 | 965.0 |
| lookup | M | cyclic | 1,847 | 9.222 | 12.9 | 2,396 | 13.7 | 17.6 | 200.3 | 143.6 | 0 | 2,085 |
| lookup | M | diamond_heavy | 22.5 | 1.967 | 3.137 | 64.6 | 6.633 | 8.386 | 11.4 | 7.170 | 0 | 530.6 |
| lookup | L | shallow_wide | 7.455 | 0.627 | 0.959 | 33.9 | 3.756 | 6.328 | 11.9 | 7.777 | 0 | 216.2 |
| lookup | L | deep_narrow | 57.7 | 4.976 | 8.620 | 166.3 | 16.2 | 26.5 | 11.6 | 6.696 | 0 | 1,393 |
| lookup | L | cyclic | 19,140 |  | 173.4 | 25,222 |  | 263.9 |  | 110.4 | 0 | 18,843 |
| lookup | L | diamond_heavy | 71.8 | 5.365 | 19.8 | 281.2 | 27.6 | 52.4 | 13.4 | 3.635 | 0 | 1,703 |
| lookup | XL | shallow_wide | 7.549 | 0.642 | 0.964 | 32.4 | 2.627 | 5.752 | 11.8 | 7.827 | 0 | 136.5 |
| lookup | XL | deep_narrow | 59.6 |  | 12.8 | 159.6 |  | 38.3 |  | 4.664 | 0 | 1,376 |
| lookup | XL | cyclic | 16,468 |  |  | 16,468 |  |  |  |  | 149 | 2,544 |
| lookup | XL | diamond_heavy | 83.3 |  | 21.0 | 477.9 |  | 75.3 |  | 3.974 | 0 | 3,218 |
