# Expressiveness: what each derived representation needs

rbac_*: rbac.stats() right after rbac.rebuild() (canonical catalogue).

| scale | shape | active_tuples | closure_rows | rbac_group_roles | rbac_permissions | rbac_role_permission_assignments | rbac_roles_with_permissions | rbac_singleton_roles | rbac_user_role_assignments |
|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | 962 | 12757 | 15 | 474 | 2213 | 120 | 106 | 535 |
| S | deep_narrow | 959 | 58207 | 15 | 474 | 4828 | 124 | 110 | 1269 |
| S | cyclic | 961 | 60106 | 15 | 487 | 2935 | 124 | 110 | 1187 |
| S | diamond_heavy | 970 | 41306 | 15 | 353 | 4664 | 122 | 107 | 882 |
