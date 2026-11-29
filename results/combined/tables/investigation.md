# Strategy A phase-gap investigation: median check latency per step (ms)

Steps in order (scripts/investigate_phase_gap.py): P1-P4 reads passes right after load and VACUUM ANALYZE (rotated = A, B, C in rotated blocks as in the harness; A_alone = A only); writes = the harness's write phase; P5, P6 after the writes; mixed_A = A's mixed sequence at 1000:1; then VACUUM ANALYZE; P7, P8.
A/B/C_median_ms: over every check of the pass. A_mixed_checks_ms: A's median over the checks the mixed sequence ran (with no write pending), for a like-for-like comparison with mixed_A. A_over_P1: A_mixed_checks_ms / P1's.

| scale | shape | step | started | seconds | on_ac | A_median_ms | B_median_ms | C_median_ms | A_mixed_checks_ms | A_over_P1 |
|---|---|---|---|---|---|---|---|---|---|---|
| M | shallow_wide | P1_rotated | 2026-11-28 23:38:44 | 9.800 | True | 1.214 | 0.094 | 0.096 | 1.157 | 1.000 |
| M | shallow_wide | P2_rotated | 2026-11-28 23:38:54 | 10.4 | True | 1.252 | 0.093 | 0.093 | 1.239 | 1.071 |
| M | shallow_wide | P3_A_alone | 2026-11-28 23:39:05 | 8.300 | True | 1.204 |  |  | 1.168 | 1.010 |
| M | shallow_wide | P4_rotated | 2026-11-28 23:39:13 | 9.900 | True | 1.225 | 0.096 | 0.091 | 1.188 | 1.027 |
| M | shallow_wide | P5_rotated | 2026-11-28 23:45:16 | 4.900 | True | 0.332 | 0.093 | 0.099 | 0.332 | 0.287 |
| M | shallow_wide | P6_A_alone | 2026-11-28 23:45:21 | 3.400 | True | 0.341 |  |  | 0.367 | 0.317 |
| M | shallow_wide | mixed_A | 2026-11-28 23:45:24 | 1.500 | True |  |  |  | 0.394 | 0.341 |
| M | shallow_wide | P7_rotated | 2026-11-28 23:45:26 | 10.7 | True | 1.317 | 0.135 | 0.129 | 1.329 | 1.149 |
| M | shallow_wide | P8_A_alone | 2026-11-28 23:45:37 | 9.100 | True | 1.320 |  |  | 1.329 | 1.149 |
