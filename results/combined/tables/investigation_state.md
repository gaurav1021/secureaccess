# Strategy A: VACUUM versus ANALYZE (A alone, median check latency, ms)

scripts/investigate_phase_gap.py --mode state. Each step is an A-alone reads pass (every check once) after the action in preceded_by. relpages, relallvisible, n_dead_tup, n_mod_since_analyze: public.relationship_tuples in pg_class / pg_stat_user_tables at that step (pg_class is updated only by VACUUM and ANALYZE, so it does not show pages that later writes made not-all-visible).

| scale | shape | step | preceded_by | A_median_ms | relpages | relallvisible | n_dead_tup | n_mod_since_analyze |
|---|---|---|---|---|---|---|---|---|
| M | shallow_wide | S1_fresh | load (VACUUM ANALYZE) | 1.311 | 116 | 116 | 0 | 0 |
| M | shallow_wide | S2_after_writes | A's write pairs | 0.370 | 116 | 116 | 800 | 1,600 |
| M | shallow_wide | S3_after_vacuum | VACUUM only | 1.334 | 127 | 127 | 0 | 1,600 |
| M | shallow_wide | S4_after_writes2 | A's write pairs | 0.374 | 127 | 127 | 800 | 3,200 |
| M | shallow_wide | S5_after_analyze | ANALYZE only | 0.334 | 137 | 16 | 800 | 0 |
