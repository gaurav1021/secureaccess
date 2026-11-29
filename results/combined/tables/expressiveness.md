# Expressiveness: what each derived representation needs

rbac_*: rbac.stats() right after rbac.rebuild() (canonical catalogue).

| scale | shape | active_tuples | closure_rows | rbac_group_roles | rbac_permissions | rbac_role_permission_assignments | rbac_roles_with_permissions | rbac_singleton_roles | rbac_user_role_assignments |
|---|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | 962 | 12,757 | 15 | 474 | 2,213 | 120 | 106 | 535 |
| S | deep_narrow | 959 | 58,207 | 15 | 474 | 4,828 | 124 | 110 | 1,269 |
| S | cyclic | 961 | 60,106 | 15 | 487 | 2,935 | 124 | 110 | 1,187 |
| S | diamond_heavy | 970 | 41,306 | 15 | 353 | 4,664 | 122 | 107 | 882 |
| M | shallow_wide | 9,653 | 767,870 | 150 | 4,683 | 15,918 | 1,225 | 1,081 | 6,334 |
| M | deep_narrow | 9,601 | 2,002,236 | 150 | 4,819 | 63,531 | 1,247 | 1,100 | 14,153 |
| M | cyclic | 9,684 | 4,409,773 | 150 | 4,615 | 28,001 | 1,261 | 1,118 | 85,969 |
| M | diamond_heavy | 9,697 | 1,175,927 | 150 | 3,537 | 52,145 | 1,257 | 1,112 | 13,234 |
| L | shallow_wide | 96,433 | 4,476,916 | 1,500 | 46,525 | 193,540 | 12,515 | 11,059 | 71,266 |
| L | deep_narrow | 96,000 | 32,373,887 | 1,500 | 48,598 | 735,738 | 12,544 | 11,091 | 145,460 |
| L | cyclic | 96,944 |  | 1,500 | 46,974 | 364,573 | 12,489 | 11,035 | 7,431,372 |
| L | diamond_heavy | 97,147 | 35,464,781 | 1,500 | 35,013 | 860,745 | 12,457 | 11,011 | 201,011 |
| XL | shallow_wide | 964,372 | 36,053,475 | 15,000 | 464,341 | 1,935,517 | 125,061 | 110,587 | 718,347 |
| XL | deep_narrow | 960,000 |  | 15,000 | 485,986 | 6,992,672 | 124,983 | 110,532 | 1,461,792 |
| XL | cyclic | 968,993 |  |  |  |  |  |  |  |
| XL | diamond_heavy | 972,543 |  | 15,000 | 350,907 | 8,606,651 | 125,064 | 110,589 | 2,292,164 |
