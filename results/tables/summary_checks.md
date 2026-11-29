# Summary: check latency per strategy (ms)

A = recursive CTE, B = closure, C = RBAC. Percentiles over completed (ok) checks of all repetitions.
A_over_B_p50 = A_p50_ms / B_p50_ms (likewise A_over_C, C_over_B). Empty where a strategy was not built.
A_not_ok: checks with no answer (depth_limit). max_allow_depth: deepest realized ALLOW path in the workload.

| scale | shape | A_p50_ms | B_p50_ms | C_p50_ms | A_p99_ms | B_p99_ms | C_p99_ms | A_over_B_p50 | A_over_C_p50 | C_over_B_p50 | A_not_ok | max_allow_depth |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | 1.616 | 0.108 | 0.109 | 5.583 | 0.423 | 0.416 | 15.0 | 14.8 | 1.009 | 0 | 4 |
| S | deep_narrow | 2.302 | 0.120 | 0.124 | 7.070 | 0.484 | 0.473 | 19.2 | 18.6 | 1.029 | 0 | 13 |
| S | cyclic | 5.497 | 0.247 | 0.253 | 20.4 | 0.737 | 0.798 | 22.3 | 21.8 | 1.024 | 0 | 11 |
| S | diamond_heavy | 2.267 | 0.163 | 0.151 | 6.168 | 0.582 | 0.763 | 13.9 | 15.0 | 0.929 | 0 | 8 |
| M | shallow_wide | 2.486 | 0.202 | 0.208 | 7.638 | 0.548 | 0.591 | 12.3 | 11.9 | 1.031 | 0 | 5 |
| M | deep_narrow | 4.253 | 0.233 | 0.247 | 10.1 | 0.515 | 0.519 | 18.3 | 17.2 | 1.061 | 0 | 20 |
| M | cyclic | 4.296 | 0.239 | 0.251 | 141.5 | 0.572 | 0.627 | 18.0 | 17.1 | 1.049 | 0 | 13 |
| M | diamond_heavy | 2.716 | 0.192 | 0.188 | 7.943 | 0.759 | 0.793 | 14.1 | 14.5 | 0.976 | 0 | 6 |
| L | shallow_wide | 1.939 | 0.152 | 0.150 | 6.933 | 0.632 | 0.534 | 12.8 | 12.9 | 0.988 | 0 | 5 |
| L | deep_narrow | 4.866 | 0.236 | 0.254 | 12.6 | 0.822 | 0.848 | 20.6 | 19.2 | 1.074 | 0 | 25 |
| L | cyclic | 21.1 |  | 0.574 | 1,773 |  | 1.671 |  | 36.8 |  | 0 | 30 |
| L | diamond_heavy | 4.949 | 0.269 | 0.277 | 30.5 | 0.818 | 0.918 | 18.4 | 17.9 | 1.031 | 0 | 8 |
| XL | shallow_wide | 1.439 | 0.125 | 0.138 | 3.207 | 0.274 | 0.331 | 11.5 | 10.4 | 1.103 | 0 | 5 |
| XL | deep_narrow | 3.510 |  | 0.187 | 12.5 |  | 1.199 |  | 18.8 |  | 0 | 22 |
| XL | cyclic | 4.296 |  |  | 10,698 |  |  |  |  |  | 855 | 76 |
| XL | diamond_heavy | 4.666 |  | 0.140 | 47.8 |  | 0.462 |  | 33.3 |  | 0 | 9 |
