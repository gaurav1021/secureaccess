# Strategy A: plan reuse versus re-planning (A alone, median, ms)

scripts/investigate_phase_gap.py --mode plancache. Session settings, set only for the investigation's own connections: auto = auto (as benchmarked); generic = plan_cache_mode = force_generic_plan; custom = plan_cache_mode = force_custom_plan; jit_off = jit = off. generic = one plan reused for every call; custom = re-planned on every call.

| scale | shape | state | auto_ms | generic_ms | custom_ms | jit_off_ms | custom_over_generic |
|---|---|---|---|---|---|---|---|
| M | shallow_wide | after VACUUM ANALYZE (all-visible) | 1.324 | 0.356 | 1.368 | 1.327 | 3.845 |
| M | shallow_wide | after writes | 0.349 | 0.313 | 1.353 | 0.330 | 4.327 |
