# Summary: derived-state size and build time per configuration

*_MB: pg_total_relation_size (heap + indexes) after load. tuples = public.relationship_tuples (shared by all).
closure_rows: rows of rebac_closure.closure; rbac_assignments: user_roles + role_permissions rows.
*_build_s: full build after the bulk load. not_built: the build exceeded its cap (see infeasible.md).

| scale | shape | active_tuples | tuples_MB | closure_rows | closure_MB | closure_rows_per_tuple | closure_build_s | rbac_assignments | rbac_MB | rbac_build_s | not_built |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | 962 | 0.391 | 12,757 | 2.492 | 13.3 | 0.226 | 2,748 | 0.680 | 0.082 |  |
| S | deep_narrow | 959 | 0.398 | 58,207 | 11.3 | 60.7 | 1.132 | 6,097 | 1.102 | 0.244 |  |
| S | cyclic | 961 | 0.406 | 60,106 | 11.4 | 62.5 | 1.112 | 4,122 | 0.906 | 0.095 |  |
| S | diamond_heavy | 970 | 0.391 | 41,306 | 7.789 | 42.6 | 0.983 | 5,546 | 0.992 | 0.096 |  |
| M | shallow_wide | 9,653 | 2.883 | 767,870 | 161.7 | 79.5 | 34.0 | 22,252 | 3.688 | 1.440 |  |
| M | deep_narrow | 9,601 | 2.883 | 2,002,236 | 421.4 | 208.5 | 96.1 | 77,684 | 10.2 | 3.605 |  |
| M | cyclic | 9,684 | 2.852 | 4,409,773 | 937.1 | 455.4 | 519.0 | 113,970 | 14.4 | 3.231 |  |
| M | diamond_heavy | 9,697 | 2.781 | 1,175,927 | 247.2 | 121.3 | 54.2 | 65,379 | 9.164 | 2.628 |  |
| L | shallow_wide | 96,433 | 27.6 | 4,476,916 | 925.5 | 46.4 | 234.6 | 264,806 | 40.9 | 15.6 |  |
| L | deep_narrow | 96,000 | 27.7 | 32,373,887 | 6,922 | 337.2 | 1,833 | 881,198 | 116.8 | 45.4 |  |
| L | cyclic | 96,944 | 28.0 |  |  |  |  | 7,795,945 | 941.4 | 259.9 | closure |
| L | diamond_heavy | 97,147 | 26.9 | 35,464,781 | 7,651 | 365.1 | 2,008 | 1,061,756 | 136.0 | 42.3 |  |
| XL | shallow_wide | 964,372 | 276.4 | 36,053,475 | 7,358 | 37.4 | 2,167 | 2,653,864 | 395.7 | 179.7 |  |
| XL | deep_narrow | 960,000 | 277.1 |  |  |  |  | 8,454,464 | 1,105 | 529.0 | closure |
| XL | cyclic | 968,993 | 277.5 |  |  |  |  |  |  |  | closure, rbac |
| XL | diamond_heavy | 972,543 | 267.4 |  |  |  |  | 10,898,815 | 1,363 | 460.0 | closure |
