# Strategy ranking per read:write ratio (fastest first)

| scale | shape | ranking 1000:1 | ranking 100:1 | ranking 10:1 | ranking 1:1 | ranking changes |
|---|---|---|---|---|---|---|
| S | shallow_wide | rebac_closure < rbac < rebac_cte | rebac_closure < rbac < rebac_cte | rebac_cte < rebac_closure < rbac | rebac_cte < rebac_closure < rbac | True |
| S | deep_narrow | rebac_closure < rbac < rebac_cte | rbac < rebac_closure < rebac_cte | rebac_cte < rbac < rebac_closure | rebac_cte < rbac < rebac_closure | True |
| S | cyclic | rebac_closure < rbac < rebac_cte | rbac < rebac_closure < rebac_cte | rbac < rebac_closure < rebac_cte | rebac_cte < rbac < rebac_closure | True |
| S | diamond_heavy | rebac_closure < rbac < rebac_cte | rebac_closure < rbac < rebac_cte | rbac < rebac_closure < rebac_cte | rebac_cte < rbac < rebac_closure | True |
