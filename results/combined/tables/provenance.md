# Where each configuration's results come from (manifest.json)

reclassification: secureaccess.analysis counts a completed write whose client-side time exceeded the statement timeout as a timeout, in every configuration (manifest flag).
phase7_harness: Phase 7 harness: after an undo retry, RESET statement_timeout removed the session's timeout; no power watchdog (power recorded before/after each configuration only).
rerun_harness: Fixed harness: undo retry restores the session's statement_timeout; power watchdog every 30 s abandons a configuration on battery (--resume re-runs it).

| configuration | source | run | status | finished_at_utc | harness_commit | harness_dirty | harness |
|---|---|---|---|---|---|---|---|
| S_shallow_wide | results | phase7 | completed | 2026-11-27T20:12:20.770153+00:00 | 0a4afb4 | True | phase7 (RESET bug, no watchdog) |
| S_deep_narrow | results | phase7 | completed | 2026-11-27T20:20:29.672521+00:00 | 0a4afb4 | True | phase7 (RESET bug, no watchdog) |
| S_cyclic | results | phase7 | completed | 2026-11-27T20:36:33.485973+00:00 | 0a4afb4 | True | phase7 (RESET bug, no watchdog) |
| S_diamond_heavy | results | phase7 | completed | 2026-11-27T20:42:35.957612+00:00 | 0a4afb4 | True | phase7 (RESET bug, no watchdog) |
| M_shallow_wide | results | phase7 | completed | 2026-11-27T21:14:44.691158+00:00 | fee5251 | True | phase7 (RESET bug, no watchdog) |
| M_deep_narrow | results | phase7 | completed | 2026-11-27T21:32:14.391517+00:00 | fee5251 | True | phase7 (RESET bug, no watchdog) |
| M_cyclic | results/rerun | rerun | completed | 2026-11-29T07:08:11.177760+00:00 | eaf0afd | True | fixed (RESET fix, power watchdog) |
| M_diamond_heavy | results | phase7 | completed | 2026-11-28T00:20:57.462561+00:00 | fee5251 | True | phase7 (RESET bug, no watchdog) |
| L_shallow_wide | results | phase7 | completed | 2026-11-28T00:46:44.882701+00:00 | dd8ee8d | True | phase7 (RESET bug, no watchdog) |
| L_deep_narrow | results | phase7 | completed | 2026-11-28T01:36:36.329052+00:00 | dd8ee8d | True | phase7 (RESET bug, no watchdog) |
| L_cyclic | results | phase7 | infeasible | 2026-11-28T11:36:36.651249+00:00 | dd8ee8d | True | phase7 (RESET bug, no watchdog) |
| L_diamond_heavy | results | phase7 | completed | 2026-11-28T14:52:53.792635+00:00 | dd8ee8d | True | phase7 (RESET bug, no watchdog) |
| XL_shallow_wide | results | phase7 | completed | 2026-11-28T15:37:44.562296+00:00 | 17144b5 | True | phase7 (RESET bug, no watchdog) |
| XL_deep_narrow | results | phase7 | completed | 2026-11-28T16:26:35.471990+00:00 | 17144b5 | True | phase7 (RESET bug, no watchdog) |
| XL_cyclic | results/rerun | rerun | completed | 2026-11-29T11:15:01.536263+00:00 | 1f6c375 | True | fixed (RESET fix, power watchdog) |
| XL_diamond_heavy | results/rerun | rerun | completed | 2026-11-29T11:56:26.594699+00:00 | af6bc98 | False | fixed (RESET fix, power watchdog) |
