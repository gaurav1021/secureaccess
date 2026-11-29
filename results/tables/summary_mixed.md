# Summary: mixed workload total time per strategy (s), complete sequences only

Empty where the sequence was incomplete or the strategy was not built (see mixed.md).
order: fastest first. A = recursive CTE, B = closure, C = RBAC. margin: second-fastest total / fastest total.
A_reads_over_mixed: Strategy A's phase gap for this configuration (phase_gap.md). Where A is fastest, A_win_exceeds_A_gap says whether A's margin is larger than that gap, i.e. whether A would still be fastest if its mixed-phase checks were as slow, relative to the mixed phase, as in the reads phase. This is a sensitivity check on the measured ranking, not a measurement.

| scale | shape | ratio | A_total_s | B_total_s | C_total_s | order | margin | A_reads_over_mixed | A_win_exceeds_A_gap |
|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | 1000:1 | 1.044 | 0.324 | 0.352 | B < C < A | 1.084 | 2.733 |  |
| S | shallow_wide | 100:1 | 3.162 | 0.462 | 0.539 | B < C < A | 1.164 | 2.733 |  |
| S | shallow_wide | 10:1 | 0.972 | 1.334 | 1.785 | A < B < C | 1.373 | 2.733 | False |
| S | shallow_wide | 1:1 | 1.000 | 13.8 | 12.4 | A < C < B | 12.4 | 2.733 | True |
| S | deep_narrow | 1000:1 | 2.584 | 0.320 | 0.312 | C < B < A | 1.024 | 2.681 |  |
| S | deep_narrow | 100:1 | 2.582 | 0.975 | 0.687 | C < B < A | 1.418 | 2.681 |  |
| S | deep_narrow | 10:1 | 2.479 | 3.495 | 2.610 | A < C < B | 1.053 | 2.681 | False |
| S | deep_narrow | 1:1 | 1.745 | 36.5 | 22.2 | A < C < B | 12.7 | 2.681 | True |
| S | cyclic | 1000:1 | 30.2 | 0.381 | 0.353 | C < B < A | 1.079 | 3.883 |  |
| S | cyclic | 100:1 | 29.3 | 0.491 | 0.661 | B < C < A | 1.346 | 3.883 |  |
| S | cyclic | 10:1 | 27.9 | 3.003 | 3.639 | B < C < A | 1.212 | 3.883 |  |
| S | cyclic | 1:1 | 14.7 | 31.6 | 18.3 | A < C < B | 1.248 | 3.883 | False |
| S | diamond_heavy | 1000:1 | 3.756 | 0.625 | 0.387 | C < B < A | 1.618 | 1.069 |  |
| S | diamond_heavy | 100:1 | 3.894 | 0.452 | 0.561 | B < C < A | 1.241 | 1.069 |  |
| S | diamond_heavy | 10:1 | 3.367 | 2.430 | 2.375 | C < B < A | 1.023 | 1.069 |  |
| S | diamond_heavy | 1:1 | 2.191 | 23.8 | 17.9 | A < C < B | 8.160 | 1.069 | True |
| M | shallow_wide | 1000:1 | 1.420 | 0.406 | 0.426 | B < C < A | 1.050 | 4.271 |  |
| M | shallow_wide | 100:1 | 1.472 | 0.592 | 0.606 | B < C < A | 1.024 | 4.271 |  |
| M | shallow_wide | 10:1 | 1.403 | 2.231 | 2.092 | A < C < B | 1.491 | 4.271 | False |
| M | shallow_wide | 1:1 | 1.195 | 236.5 | 14.8 | A < C < B | 12.4 | 4.271 | True |
| M | deep_narrow | 1000:1 | 2.599 | 0.481 | 0.718 | B < C < A | 1.493 | 2.519 |  |
| M | deep_narrow | 100:1 | 2.568 | 1.323 | 0.790 | C < B < A | 1.675 | 2.519 |  |
| M | deep_narrow | 10:1 | 2.532 | 12.6 | 3.118 | A < C < B | 1.232 | 2.519 | False |
| M | deep_narrow | 1:1 | 1.733 | 96.5 | 28.1 | A < C < B | 16.2 | 2.519 | True |
| M | cyclic | 1000:1 | 203.9 | 1.452 | 1.275 | C < B < A | 1.139 | 1.875 |  |
| M | cyclic | 100:1 | 203.9 | 3.776 | 3.320 | C < B < A | 1.137 | 1.875 |  |
| M | cyclic | 10:1 | 209.7 | 82.6 | 28.5 | C < B < A | 2.902 | 1.875 |  |
| M | cyclic | 1:1 | 109.3 | 477.2 | 103.5 | C < A < B | 1.056 | 1.875 |  |
| M | diamond_heavy | 1000:1 | 1.816 | 0.495 | 0.392 | C < B < A | 1.263 | 2.640 |  |
| M | diamond_heavy | 100:1 | 1.798 | 0.669 | 0.656 | C < B < A | 1.020 | 2.640 |  |
| M | diamond_heavy | 10:1 | 1.821 | 17.4 | 2.616 | A < C < B | 1.437 | 2.640 | False |
| M | diamond_heavy | 1:1 | 1.422 |  | 27.5 | A < C | 19.3 | 2.640 | True |
| L | shallow_wide | 1000:1 | 1.294 | 0.491 | 0.384 | C < B < A | 1.278 | 3.605 |  |
| L | shallow_wide | 100:1 | 1.316 | 0.569 | 0.561 | C < B < A | 1.014 | 3.605 |  |
| L | shallow_wide | 10:1 | 1.272 | 8.106 | 2.169 | A < C < B | 1.706 | 3.605 | False |
| L | shallow_wide | 1:1 | 1.111 | 171.9 | 15.8 | A < C < B | 14.2 | 3.605 | True |
| L | deep_narrow | 1000:1 | 3.639 | 0.734 | 0.646 | C < B < A | 1.137 | 2.835 |  |
| L | deep_narrow | 100:1 | 3.868 | 0.984 | 0.782 | C < B < A | 1.259 | 2.835 |  |
| L | deep_narrow | 10:1 | 3.358 | 14.1 | 4.889 | A < C < B | 1.456 | 2.835 | False |
| L | deep_narrow | 1:1 | 2.196 | 96.1 | 38.2 | A < C < B | 17.4 | 2.835 | True |
| L | cyclic | 1000:1 | 1,111 |  | 0.662 | C < A | 1,678 | 1.619 |  |
| L | cyclic | 100:1 |  |  | 67.8 | C |  | 1.619 |  |
| L | diamond_heavy | 1000:1 | 7.475 | 0.542 | 0.636 | B < C < A | 1.173 | 2.991 |  |
| L | diamond_heavy | 100:1 | 7.244 | 0.889 | 0.995 | B < C < A | 1.119 | 2.991 |  |
| L | diamond_heavy | 10:1 | 6.748 | 59.8 | 10.5 | A < C < B | 1.549 | 2.991 | False |
| L | diamond_heavy | 1:1 | 2.776 |  | 85.9 | A < C | 30.9 | 2.991 | True |
| XL | shallow_wide | 1000:1 | 0.642 | 0.155 | 0.188 | B < C < A | 1.213 | 3.247 |  |
| XL | shallow_wide | 100:1 | 0.702 | 0.238 | 0.305 | B < C < A | 1.279 | 3.247 |  |
| XL | shallow_wide | 10:1 | 0.699 | 1.068 | 1.194 | A < B < C | 1.527 | 3.247 | False |
| XL | shallow_wide | 1:1 | 0.588 | 6.551 | 6.109 | A < C < B | 10.4 | 3.247 | True |
| XL | deep_narrow | 1000:1 | 1.803 |  | 0.223 | C < A | 8.104 | 2.029 |  |
| XL | deep_narrow | 100:1 | 1.913 |  | 0.472 | C < A | 4.057 | 2.029 |  |
| XL | deep_narrow | 10:1 | 2.372 |  | 2.270 | C < A | 1.045 | 2.029 |  |
| XL | deep_narrow | 1:1 | 1.237 |  | 15.1 | A < C | 12.2 | 2.029 | True |
| XL | cyclic | 1000:1 |  |  |  |  |  | 3.370 |  |
| XL | cyclic | 100:1 |  |  |  |  |  | 3.370 |  |
| XL | cyclic | 10:1 |  |  |  |  |  | 3.370 |  |
| XL | cyclic | 1:1 |  |  |  |  |  | 3.370 |  |
| XL | diamond_heavy | 1000:1 | 6.627 |  | 0.241 | C < A | 27.5 | 2.129 |  |
| XL | diamond_heavy | 100:1 | 7.514 |  | 0.476 | C < A | 15.8 | 2.129 |  |
| XL | diamond_heavy | 10:1 | 6.736 |  | 2.436 | C < A | 2.765 | 2.129 |  |
| XL | diamond_heavy | 1:1 | 2.562 |  | 29.6 | A < C | 11.6 | 2.129 | True |
