# Benchmark profile per scale (results/env.json, profile 'full')

Effective values: the profile's base values with each scale's overrides applied.

| scale | checks | reps | warmup | lookups | expands | writes_per_type | mixed_ops | statement_timeout_s | timeout_skip_after | config_time_cap_s | build_time_cap_s | build_timeout_s | disk_cap_gb | verify_max_build_s | ratios | reduced_build_caps |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S | 5,000 | 3 | 500 | 500 | 500 | 100 | 2,002 | 30 | 20 | 3,600 | 1,800 | 3,600 | 10 | 1,800 | 1000:1, 100:1, 10:1, 1:1 |  |
| M | 5,000 | 3 | 500 | 500 | 500 | 100 | 2,002 | 30 | 20 | 14,400 | 3,600 | 3,600 | 20 | 1,800 | 1000:1, 100:1, 10:1, 1:1 |  |
| L | 5,000 | 3 | 500 | 100 | 100 | 100 | 2,002 | 30 | 20 | 36,000 | 9,000 | 9,000 | 40 | 1,800 | 1000:1, 100:1, 10:1, 1:1 | cyclic:rebac_closure 1800 s |
| XL | 1,000 | 3 | 500 | 50 | 25 | 25 | 1,002 | 30 | 20 | 28,800 | 9,000 | 9,000 | 60 | 1,800 | 1000:1, 100:1, 10:1, 1:1 | cyclic:rbac 1800 s, cyclic:rebac_closure 1800 s, deep_narrow:rebac_closure 1800 s, diamond_heavy:rebac_closure 1800 s |
