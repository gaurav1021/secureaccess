# Strategy ranking per read:write ratio (fastest first)

Complete sequences only (see mixed.md). A ranking lists only the strategies with a complete sequence at that ratio; strategies not built within their caps are absent.
ranking changes: the order of the strategies complete at every ratio differs between ratios (n/a when fewer than two strategies are complete at every ratio).

| scale | shape | ranking 1000:1 | ranking 100:1 | ranking 10:1 | ranking 1:1 | ranking changes | excluded (incomplete) |
|---|---|---|---|---|---|---|---|
| S | shallow_wide | rebac_closure < rbac < rebac_cte | rebac_closure < rbac < rebac_cte | rebac_cte < rebac_closure < rbac | rebac_cte < rbac < rebac_closure | True |  |
| S | deep_narrow | rbac < rebac_closure < rebac_cte | rbac < rebac_closure < rebac_cte | rebac_cte < rbac < rebac_closure | rebac_cte < rbac < rebac_closure | True |  |
| S | cyclic | rbac < rebac_closure < rebac_cte | rebac_closure < rbac < rebac_cte | rebac_closure < rbac < rebac_cte | rebac_cte < rbac < rebac_closure | True |  |
| S | diamond_heavy | rbac < rebac_closure < rebac_cte | rebac_closure < rbac < rebac_cte | rbac < rebac_closure < rebac_cte | rebac_cte < rbac < rebac_closure | True |  |
| M | shallow_wide | rebac_closure < rbac < rebac_cte | rebac_closure < rbac < rebac_cte | rebac_cte < rbac < rebac_closure | rebac_cte < rbac | True | rebac_closure 1:1 |
| M | deep_narrow | rebac_closure < rbac < rebac_cte | rbac < rebac_closure < rebac_cte | rebac_cte < rbac < rebac_closure | rebac_cte < rbac < rebac_closure | True |  |
| M | cyclic | rebac_closure < rbac < rebac_cte | rbac < rebac_closure < rebac_cte | rbac < rebac_closure < rebac_cte | rebac_cte < rbac < rebac_closure | True |  |
| M | diamond_heavy | rbac < rebac_closure < rebac_cte | rbac < rebac_closure < rebac_cte | rebac_cte < rbac < rebac_closure | rebac_cte < rbac | True | rebac_closure 1:1 |
| L | shallow_wide | rbac < rebac_closure < rebac_cte | rbac < rebac_closure < rebac_cte | rebac_cte < rbac < rebac_closure | rebac_cte < rbac | True | rebac_closure 1:1 |
| L | deep_narrow | rbac < rebac_closure < rebac_cte | rbac < rebac_closure < rebac_cte | rebac_cte < rbac < rebac_closure | rebac_cte < rbac < rebac_closure | True |  |
| L | cyclic | rbac < rebac_cte |  |  |  | n/a | rbac 100:1, rebac_cte 100:1 |
| L | diamond_heavy | rebac_closure < rbac < rebac_cte | rebac_closure < rbac < rebac_cte | rebac_cte < rbac < rebac_closure | rebac_cte < rbac | True | rebac_closure 1:1 |
| XL | shallow_wide | rebac_closure < rbac < rebac_cte | rebac_closure < rbac < rebac_cte | rebac_cte < rebac_closure < rbac | rebac_cte < rbac < rebac_closure | True |  |
| XL | deep_narrow | rbac < rebac_cte | rbac < rebac_cte | rbac < rebac_cte | rebac_cte < rbac | True |  |
| XL | cyclic |  |  |  |  | n/a | rebac_cte 1000:1, rebac_cte 100:1, rebac_cte 10:1, rebac_cte 1:1 |
| XL | diamond_heavy | rbac < rebac_cte | rbac < rebac_cte | rbac < rebac_cte | rebac_cte < rbac | True |  |
