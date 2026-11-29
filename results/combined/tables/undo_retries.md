# Undo retries: an undo that failed and was retried once without a timeout

benchmark._undo sets statement_timeout = 0 for the retry and then runs RESET statement_timeout, which restores the server default (no timeout), not the harness's per-session 30 s setting. Every later operation on that connection (the rest of that repetition's writes, or the rest of that mixed sequence) therefore ran with no statement timeout. Fixed in the harness after the Phase 7 run.
connection: the repetition (writes phase) or ratio (mixed phase) whose connection the retry ran on. seconds: the retry only; the failed first attempt is not recorded.

| scale | shape | strategy | source_phase | connection | op_type | seq | label | seconds |
|---|---|---|---|---|---|---|---|---|
| L | cyclic | rbac | writes | rep 0 | add_member | 4 | undo_retry_after_timeout | 45.4 |
| L | cyclic | rbac | writes | rep 1 | add_member | 4 | undo_retry_after_timeout | 32.7 |
| L | cyclic | rbac | writes | rep 2 | add_member | 18 | undo_retry_after_timeout | 31.6 |
| L | diamond_heavy | rebac_closure | writes | rep 0 | add_member | 515 | undo_retry_after_timeout | 653.1 |
| L | diamond_heavy | rebac_closure | writes | rep 1 | add_member | 515 | undo_retry_after_timeout | 677.3 |
| L | diamond_heavy | rebac_closure | writes | rep 2 | add_member | 515 | undo_retry_after_timeout | 673.7 |
| L | shallow_wide | rebac_closure | writes | rep 1 | add_member | 312 | undo_retry_after_timeout | 99.7 |
| L | shallow_wide | rebac_closure | writes | rep 2 | add_member | 312 | undo_retry_after_timeout | 99.2 |
| M | diamond_heavy | rebac_closure | writes | rep 0 | add_member | 403 | undo_retry_after_timeout | 5.243 |
| M | diamond_heavy | rebac_closure | writes | rep 1 | add_member | 403 | undo_retry_after_timeout | 4.886 |
| M | diamond_heavy | rebac_closure | writes | rep 2 | add_member | 403 | undo_retry_after_timeout | 5.016 |
| M | shallow_wide | rebac_closure | writes | rep 0 | add_member | 410 | undo_retry_after_timeout | 63.1 |
| M | shallow_wide | rebac_closure | writes | rep 1 | add_member | 410 | undo_retry_after_timeout | 66.5 |
| M | shallow_wide | rebac_closure | writes | rep 2 | add_member | 284 | undo_retry_after_timeout | 38.0 |
| L | cyclic | rbac | mixed | ratio 100:1 | add_member | 1,009 | undo_retry_after_timeout | 32.8 |
| L | shallow_wide | rebac_closure | mixed | ratio 1:1 | add_member | 1,251 | undo_retry_after_timeout | 97.6 |
| M | diamond_heavy | rebac_closure | mixed | ratio 1:1 | add_member | 1,613 | undo_retry_after_timeout | 5.254 |
| M | shallow_wide | rebac_closure | mixed | ratio 1:1 | add_member | 1,139 | undo_retry_after_timeout | 36.5 |
