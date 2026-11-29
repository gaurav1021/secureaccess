# Infeasible runs (a cap was exceeded)

scope=strategy: that strategy could not be built within its cap; the others ran.
scope=config: the configuration stopped at this phase; earlier phases' data is kept.
config_elapsed_s: time since the configuration started when the cap was hit.
build_elapsed_s, rows_built, rows_per_s: measured progress of the cancelled build (rolled back). rows_built counts rows inserted into the strategy's derived tables (pg_stat_all_tables.n_tup_ins, which includes rolled-back inserts); rows_staged counts rows in the build's temporary staging tables. These are measurements, not projections.
cap_kind: reduced = the approved 30-minute attempt for builds that planning probes projected far above the standard cap (CLAUDE.md 11.3).

| scale | shape | scope | strategy | phase | reason | config_elapsed_s | build_elapsed_s | cap_s | cap_kind | rows_built | rows_per_s | rows_staged | max_db_GB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L | cyclic | strategy | rebac_closure | build | build exceeded 1800 s | 1,808 | 1,800 | 1,800 | reduced | 27,814,562 | 15,452 | 0 | 7.217 |
| L | cyclic | config |  | mixed | time cap 36000 s exceeded | 36,000 |  |  |  |  |  |  | 7.217 |
| XL | cyclic | strategy | rebac_closure | build | build exceeded 1800 s | 1,872 | 1,800 | 1,800 | reduced | 25,328,026 | 14,068 | 0 | 5.156 |
| XL | cyclic | strategy | rbac | build | build exceeded 1800 s | 3,677 | 1,804 | 1,800 | reduced | 0 | 0.000 | 1,538,808 | 5.156 |
| XL | deep_narrow | strategy | rebac_closure | build | build exceeded 1800 s | 1,872 | 1,800 | 1,800 | reduced | 29,475,333 | 16,375 | 0 | 8.368 |
| XL | diamond_heavy | strategy | rebac_closure | build | build exceeded 1800 s | 1,858 | 1,800 | 1,800 | reduced | 30,925,746 | 17,181 | 0 | 6.482 |
