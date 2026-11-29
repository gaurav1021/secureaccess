# Run timeline and power source per configuration

minutes: from the load phase's start to the configuration's end. phases_on_battery: phases with any minutes on battery (power_by_phase.md).

| scale | shape | start | end | minutes | battery_minutes | phases_on_battery |
|---|---|---|---|---|---|---|
| L | shallow_wide | 2026-11-27 18:21:34 | 2026-11-27 18:46:44 | 25.2 | 0.000 |  |
| L | deep_narrow | 2026-11-27 18:46:45 | 2026-11-27 19:36:35 | 49.8 | 0.000 |  |
| L | cyclic | 2026-11-27 19:36:36 | 2026-11-28 05:36:36 | 600.0 | 266.3 | load, reads, writes |
| L | diamond_heavy | 2026-11-28 05:36:36 | 2026-11-28 08:52:53 | 196.3 | 0.000 |  |
| M | shallow_wide | 2026-11-27 14:43:16 | 2026-11-27 15:14:44 | 31.5 | 0.000 |  |
| M | deep_narrow | 2026-11-27 15:14:44 | 2026-11-27 15:32:13 | 17.5 | 0.000 |  |
| M | cyclic | 2026-11-27 15:32:14 | 2026-11-27 17:58:05 | 145.9 | 75.5 | reads, writes, mixed |
| M | diamond_heavy | 2026-11-27 17:58:05 | 2026-11-27 18:20:57 | 22.9 | 0.000 |  |
| S | shallow_wide | 2026-11-27 14:08:53 | 2026-11-27 14:12:20 | 3.450 | 0.000 |  |
| S | deep_narrow | 2026-11-27 14:12:20 | 2026-11-27 14:20:29 | 8.150 | 0.000 |  |
| S | cyclic | 2026-11-27 14:20:29 | 2026-11-27 14:36:33 | 16.1 | 0.000 |  |
| S | diamond_heavy | 2026-11-27 14:36:33 | 2026-11-27 14:42:35 | 6.033 | 0.000 |  |
| XL | shallow_wide | 2026-11-28 08:53:43 | 2026-11-28 09:37:44 | 44.0 | 0.000 |  |
| XL | deep_narrow | 2026-11-28 09:37:46 | 2026-11-28 10:26:35 | 48.8 | 0.000 |  |
| XL | cyclic | 2026-11-28 10:26:37 | 2026-11-28 16:43:56 | 377.3 | 200.1 | reads, mixed, consistency, plans, verify |
| XL | diamond_heavy | 2026-11-28 16:43:58 | 2026-11-28 17:31:53 | 47.9 | 47.9 | load, reads, writes, mixed, consistency, verify |
