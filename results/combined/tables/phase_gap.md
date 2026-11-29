# Same checks, two phases: median check latency in the reads and mixed phases

checks: distinct checks the mixed phase ran (the first checks of the workload list); reads_median_ms is the reads-phase median over those same checks (all repetitions); mixed_median_ms over the mixed-phase executions with no write pending, all ratios. reads_over_mixed > 1: the check ran faster in the mixed phase.
The two phases differ in order (reads run first, right after VACUUM ANALYZE; mixed runs after the write phase) and in connection use (reads interleave three connections in blocks of 250 operations; each mixed sequence uses one connection). Cause (investigation*.md): PostgreSQL re-plans Strategy A's queries on every call right after VACUUM (all pages all-visible) and reuses a generic plan after writes; the reads phase ran right after VACUUM ANALYZE, the mixed phase after the write phase.

| scale | shape | strategy | checks | reads_median_ms | mixed_median_ms | reads_over_mixed |
|---|---|---|---|---|---|---|
| S | shallow_wide | rebac_cte | 1,700 | 1.419 | 0.519 | 2.733 |
| S | shallow_wide | rebac_closure | 1,700 | 0.101 | 0.164 | 0.616 |
| S | shallow_wide | rbac | 1,700 | 0.103 | 0.156 | 0.659 |
| S | deep_narrow | rebac_cte | 1,700 | 2.072 | 0.773 | 2.681 |
| S | deep_narrow | rebac_closure | 1,700 | 0.122 | 0.156 | 0.781 |
| S | deep_narrow | rbac | 1,700 | 0.124 | 0.163 | 0.761 |
| S | cyclic | rebac_cte | 1,700 | 5.560 | 1.432 | 3.883 |
| S | cyclic | rebac_closure | 1,700 | 0.260 | 0.175 | 1.490 |
| S | cyclic | rbac | 1,700 | 0.249 | 0.179 | 1.386 |
| S | diamond_heavy | rebac_cte | 1,700 | 1.732 | 1.620 | 1.069 |
| S | diamond_heavy | rebac_closure | 1,700 | 0.129 | 0.188 | 0.690 |
| S | diamond_heavy | rbac | 1,700 | 0.127 | 0.176 | 0.718 |
| M | shallow_wide | rebac_cte | 1,700 | 1.747 | 0.409 | 4.271 |
| M | shallow_wide | rebac_closure | 1,700 | 0.139 | 0.176 | 0.789 |
| M | shallow_wide | rbac | 1,700 | 0.155 | 0.162 | 0.955 |
| M | deep_narrow | rebac_cte | 1,700 | 3.229 | 1.282 | 2.519 |
| M | deep_narrow | rebac_closure | 1,700 | 0.207 | 0.180 | 1.148 |
| M | deep_narrow | rbac | 1,700 | 0.205 | 0.271 | 0.758 |
| M | cyclic | rebac_cte | 1,700 | 3.300 | 1.325 | 2.491 |
| M | cyclic | rebac_closure | 1,700 | 0.101 | 0.151 | 0.668 |
| M | cyclic | rbac | 1,700 | 0.122 | 0.151 | 0.807 |
| M | diamond_heavy | rebac_cte | 1,700 | 2.173 | 0.823 | 2.640 |
| M | diamond_heavy | rebac_closure | 1,700 | 0.154 | 0.161 | 0.955 |
| M | diamond_heavy | rbac | 1,700 | 0.148 | 0.178 | 0.830 |
| L | shallow_wide | rebac_cte | 1,700 | 1.525 | 0.423 | 3.605 |
| L | shallow_wide | rebac_closure | 1,700 | 0.140 | 0.170 | 0.828 |
| L | shallow_wide | rbac | 1,700 | 0.145 | 0.176 | 0.823 |
| L | deep_narrow | rebac_cte | 1,700 | 3.895 | 1.374 | 2.835 |
| L | deep_narrow | rebac_closure | 1,700 | 0.223 | 0.280 | 0.799 |
| L | deep_narrow | rbac | 1,700 | 0.230 | 0.242 | 0.950 |
| L | cyclic | rebac_cte | 1,000 | 9.062 | 5.599 | 1.619 |
| L | cyclic | rbac | 1,500 | 0.597 | 0.275 | 2.170 |
| L | diamond_heavy | rebac_cte | 1,700 | 4.625 | 1.546 | 2.991 |
| L | diamond_heavy | rebac_closure | 1,700 | 0.275 | 0.220 | 1.251 |
| L | diamond_heavy | rbac | 1,700 | 0.258 | 0.218 | 1.181 |
| XL | shallow_wide | rebac_cte | 1,000 | 1.439 | 0.443 | 3.247 |
| XL | shallow_wide | rebac_closure | 1,000 | 0.125 | 0.146 | 0.855 |
| XL | shallow_wide | rbac | 1,000 | 0.138 | 0.156 | 0.884 |
| XL | deep_narrow | rebac_cte | 1,000 | 3.510 | 1.730 | 2.029 |
| XL | deep_narrow | rbac | 1,000 | 0.187 | 0.187 | 1.001 |
| XL | cyclic | rebac_cte | 715 | 2.787 | 1.036 | 2.692 |
| XL | diamond_heavy | rebac_cte | 1,000 | 2.900 | 1.782 | 1.628 |
| XL | diamond_heavy | rbac | 1,000 | 0.097 | 0.152 | 0.633 |
