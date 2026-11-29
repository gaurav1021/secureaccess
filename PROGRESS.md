# SecureAccess — Progress Log

## 2026-11-29 — report-v2.2: reference fixes

- [6] now cites `plan_cache_mode` from Section 19.7 Query Planning (Other Planner Options); Client Connection Defaults is kept for `statement_timeout` only. [6] is now cited in the text where recursive CTEs, `statement_timeout` and `plan_cache_mode` are used.
- New references [8] PREPARE (generic and custom plans) and [9] PL/pgSQL Under the Hood: Plan Caching, cited in the plan-cache section. Both URLs, and the three pages of [6], were confirmed to load (HTTP 200) with the expected page titles.
- [5] retitled "AuthZed Documentation (SpiceDB)".
- [7] cited as the source of delete-and-rederive (DRed) in Background and in Strategy B's description.
- Every web reference gets the access date 2026-11-29; `report/references_to_verify.md` marks every reference as verified.
- `check_report_numbers.py --results-dir results/combined`: 37 tables, 0 differ; 1,284 numbers in 46 units checked, 0 problems.

## 2026-11-29 — report-v2.1: session-to-session variance; rerun merged into main

### M_cyclic: Phase 7 versus re-run
- In Phase 7, M_cyclic's load phase (8.8 min) ran wholly on mains power; its reads phase (65.7 min) ran its last 11.0 min on battery (`results/tables/power_by_phase.md`), and its writes and most of its mixed phase on battery.
- The battery period did not cover the Phase 7 checks. The reads phase runs, per repetition, the checks (blocks 0–19), then the lookups (20–21), then the expands (22–23). Summing the recorded latencies in that order puts the last check at minute 47.1 of the phase (48.4 at most, counting all 1.3 min of client overhead), before the battery period began at minute 54.7. The battery tail fell on the last repetition's lookups and expands. B's and C's Phase 7 check medians are flat across the three repetitions (0.229–0.265 ms), and Phase 7's other M configurations, whose reads phases ran wholly on mains, show 0.188–0.247 ms; the re-run shows 0.087–0.110 ms.
- So the 63 % drop in B's and C's check p50 (0.239/0.251 → 0.089/0.093 ms) and the closure build's drop (519 s → 144 s, both on mains) are session-to-session differences, not battery effects. The cause of the session difference was not determined.
- The effect is not uniform across strategies: A's check p50 fell 25 % (4.296 → 3.212 ms), so A/B went from 18.0 to 36.3 while C/B stayed at 1.05. Within each re-run configuration the order of the strategies' median checks was the same in both sessions, but M_cyclic's measured mixed-phase bracket changed.

### Built
- `build_report.py`: per-configuration tables get a `session` column (`phase7` / `rerun`, from the manifest) when the results combine two sessions; a new limitation, "Session-to-session variance", built from the two directories' tables with citations.
- Branch `rerun` merged into `main` (fast-forward); tag `report-v2.1`.

### Test results
- `pytest`: **427 passed**.
- `check_report_numbers.py --results-dir results/combined`: 37 tables, 0 differ; 1,284 numbers in 46 units checked, 0 problems.

## 2026-11-29 — Re-run, Strategy A plan-cache investigation, report-v2

Branch `rerun`, started from tag `report-v1` (the user's choice; `report-v1.1` did not exist). Nothing under `results/` was modified; new output is in `results/rerun/` and `results/combined/`. `report-v1` remains the fallback.

### Built
- **`--results-dir`** (default `results/`) in `scripts/run_benchmarks.py` (alias `--out`), `secureaccess.analysis`, `make_report_figures.py`, `build_report.py` and `check_report_numbers.py`. A test checks that raw data, plans, logs, `env.json`, `power_log.csv` and `power_events.csv` all go to the chosen directory and that `results/` is unchanged.
- **Power watchdog** (`secureaccess/runcontrol.py`): reads the power source every 30 s with `GetSystemPowerStatus` (no process started). On battery it cancels the running configuration, leaves it unfinished and exits with code 75; `--resume` re-runs it from the start. Every change goes to `power_log.csv`; the harness also writes its console log to `logs/run_<scales>.log` and the Windows power events of the run to `power_events.csv`.
- **`scripts/combine_results.py`**: builds `results/combined/` from the 3 re-run configurations and the other 13 copied unchanged from `results/`, with a `manifest.json` (source, run, status, harness commit per configuration; `reclassify_over_limit_writes: true`).
- **Analysis**: the 30 s over-limit reclassification (completed writes over the limit count as timeouts, raw durations kept in the `over_limit` tables) applied to all 16 configurations when the manifest asks for it; `provenance.md`; three investigation tables.
- **`scripts/investigate_phase_gap.py`** (modes `passes`, `state`, `plancache`), writing to `results/rerun/investigation/`.
- **Report v2**: a new section on Strategy A's plan-cache sensitivity; the crossover stated per plan mode (measured with plan reuse, estimated with re-planning); provenance and power section; Future work; one battery note under aggregate tables instead of daggers on every cell; full references in `report/references_to_verify.md` (written from memory, to be verified; the report's list is unchanged).
- `check_report_numbers.py` now copies every input of the analysis (including `manifest.json` and `investigation/`) into its temporary regeneration, skipping nested results directories.

### Checks before the re-run
- Power test: 1 h on mains with the battery full, 313 readings, no switch to battery (2026-11-28 22:37–23:37).
- PostgreSQL settings: all 12 recorded settings match the Phase 7 `env.json` (18.6). Code since the Phase 7 run: no change in `sql/`, adapters, generator, workload, oracle or `db.py`; `benchmark.py` changes are the RESET fix and the two steps above.

### Strategy A investigation (M_shallow_wide, mains power, `secureaccess_bench`)
- Not warm-up (second reads pass 1.071× the first), not eviction (A alone 1.168 ms vs rotated 1.188 ms), not JIT (1.327 ms with JIT off).
- Database state: after the write phase A's median drops to 0.332 ms; after a new VACUUM ANALYZE it is 1.329 ms again. VACUUM alone restores the slow state; ANALYZE alone does not.
- Mechanism: PL/pgSQL plan cache, `plan_cache_mode = auto`. With every page all-visible (right after VACUUM) PostgreSQL re-plans A's queries on every call (custom plans); after writes it reuses the generic plan. Forced: generic 0.356 ms, custom 1.368 ms (all-visible); 0.313 / 1.353 ms after writes. B and C stayed at 0.091–0.135 ms.
- The cause is in the measured system, not in the harness. The user chose option 3: no harness fix; both modes are reported, the re-planning crossover as an estimate.

### Re-run (fixed harness, mains power throughout, 0 restarts, no power change logged)
- M_cyclic (2026-11-28 23:57 – 11-29 01:08), XL_cyclic (01:10–05:15), XL_diamond_heavy (05:15–05:56). L_cyclic was not re-run (user's decision).
- Same operation, timeout, depth-limit and build-cap outcomes as Phase 7 in each configuration; every check agreed with its oracle label; `config_problems` empty; the RBAC verification at M_cyclic and XL_diamond_heavy and the closure verification at M_cyclic passed.
- Faster on mains power, for every strategy: e.g. M_cyclic check p50 A 4.30 → 3.21 ms, B 0.239 → 0.089 ms, C 0.251 → 0.093 ms; XL_cyclic A 4.30 → 2.79 ms; XL_diamond_heavy A 4.67 → 2.90 ms, C 0.140 → 0.097 ms. Capped closure builds got further in 30 min (XL_cyclic 25.3 M → 39.1 M rows; XL_diamond_heavy 30.9 M → 48.1 M).
- Crossover: the estimated (re-planning) statement is unchanged — between 10:1 and 1:1 in 12 configurations, A fastest at no ratio at S, M, L cyclic, XL_cyclic not comparable. The measured (plan-reuse) bracket changed only for M_cyclic: A now wins at 1:1 (within its phase gap), so it moves from "A fastest at no ratio" to "between 10:1 and 1:1".

### Known issues
- L_cyclic still contains phases run on battery; its numbers carry †.
- Two harness versions in one result set (recorded in the manifest and the report).
- The plan-cache investigation covered one configuration.
- References in `report/references_to_verify.md` are unverified.

### Test results
- `pytest`: **427 passed** (97.5 s), including the property-based tests at their configured example counts and the re-run harness tests.
- `check_report_numbers.py --results-dir results/combined`: 37 tables regenerated from raw, 0 differ; 1,272 numbers in 45 units checked, 0 problems. `--results-dir results`: 33 tables, 0 differ (the Phase 7 tables still regenerate identically).
- Every † in `report/report.md` belongs to L_cyclic.
- **Clean-clone reproduction** (no benchmark, no database): `5b82d2f` cloned into an empty folder (`core.autocrlf=true`); only the README steps (venv, `pip install`, `secureaccess.analysis --results-dir results\combined`, `make_report_figures.py`, `build_report.py`, `check_report_numbers.py`, all with `--results-dir results\combined`). The check exited with 0 (37 tables, 0 differ; 0 number problems) and `git status` in the clone listed no modified or new files.

## 2026-11-28 — Phase 8: analysis, report, number check, reproduction

The user decided not to re-run the battery-affected configurations and to write the report from the Phase 7 results.

### Built
- **Report pipeline**, no hand-typed numbers:
  - `secureaccess.analysis` writes every table from `results/raw`, `env.json`, `results/logs` and `results/power_events.csv`.
  - `scripts/make_report_figures.py --results` draws the report figures; figure 3 now uses the Phase 7 M results.
  - `scripts/build_report.py --results` fills `report/report_template.md` with cells copied from the tables, and computes the data-dependent sentences: verdicts, rankings, crossover brackets, skipped verifications.
  - `scripts/check_report_numbers.py`:
    - regenerates every table from raw into a temporary directory and requires byte equality
    - checks every number in the report against the source it cites (row-level for tables)
    - tampering with a table cell or a prose number makes it fail
- **New generated tables:**
  - `profile`, `design`
  - `power_by_phase`, `power_by_config`: harness logs overlaid with the Windows power events
  - `verification_totals`, `status_totals`
  - `summary_*`: checks, lookups, writes, storage, mixed, consistency
  - `phase_gap`
  - `crossover_bracket`, `crossover_bracket_summary`
  - `over_limit`, `over_limit_summary`, `over_limit_totals`
  - `undo_retries`
  - The harness console logs are now committed in `results/logs/`.
- **README:** setup, and regenerating every table, figure and the report from the committed results without a database.

### Findings recorded in the report
- **Battery:** M_cyclic, L_cyclic, XL_cyclic and XL_diamond_heavy ran partly or wholly on battery; every number from an affected phase carries a dagger.
- **Strategy A's phase gap:** on the same checks, A's median is 1.1–4.3× lower in the mixed phase than in the reads phase (B and C 0.4–2.2×). The cause was not determined. It is present in configurations that ran on mains power throughout.
- **Crossover:** stated as a range. A's win counts as robust only where its margin exceeds its own phase gap.
  - With that rule, the crossover lies between 10:1 and 1:1 in 12 configurations.
  - A has no robust win at S_cyclic, M_cyclic or L_cyclic.
  - XL_cyclic is not comparable (only A was built).
- **Harness bug, found in Phase 8:**
  - **What it did:** `benchmark._undo` retried a timed-out undo with `statement_timeout = 0` and then ran `RESET statement_timeout`. That restores the server default (no timeout), not the session's 30 s.
  - **Effect:** every later operation on that connection ran unbounded. All 494 writes labelled over_limit (completed, over 30 s end to end; 452 RBAC at L_cyclic, 42 closure) ran after one of the 18 undo retries. So timeout counts are understated, and those values are inside the write percentiles.
  - **Not affected:** reads, and Strategy A.
  - **Fix:** the session's own setting is now restored, with a regression test (`test_undo_retry_restores_the_session_statement_timeout`; it fails on the old code). The committed results predate the fix.
  - **Commit-time work:** a separate probe confirmed that `statement_timeout` also does not cover work done at commit. That is stated, but it is not the cause of these over_limit writes.
- **RBAC member removal** (code read, not changed): the candidates are scoped. Only (affected group, candidate user) pairs are examined and deleted, and no `role_permissions` rows are touched. The re-check is not scoped: for every affected group (the group and all groups enclosing it) it walks the whole userset graph that group reaches, before probing the candidate users' tuples. This is why C's `remove_member` is slow on cyclic graphs although it writes few rows.
- **Skipped closure verifications:** L_deep_narrow, L_diamond_heavy and XL_shallow_wide (builds of 1,833 s, 2,008 s and 2,167 s, above the 1,800 s limit). Every benchmarked check there matched the oracle.

### Test results
- `pytest`: **420 passed**.
- `check_report_numbers.py`: 33 tables regenerated identically; 1,196 numbers in 34 units checked; 0 problems.
- **Clean-clone reproduction** (no benchmark run, no database):
  - `0af540e` was cloned into a new empty folder (Windows checkout with `core.autocrlf=true`).
  - Only the README steps were followed: venv, `pip install`, `secureaccess.analysis results`, `make_report_figures.py --results results`, `build_report.py --results results`, `check_report_numbers.py`.
  - The check exited with 0.
  - `git status` in the clone listed no modified or new files, so every regenerated table, figure, the figure-3 values and `report/report.md` match the commit.
  - Follow-up: the checker's table comparison now ignores line endings, so it also passes on a CRLF checkout before step 2 rewrites the tables.

## 2026-11-28 — Phase 7: full benchmark run (S, M, L, XL)

All 16 configurations (4 scales × 4 shapes) ran with the approved `full` profile (CLAUDE.md 11.3), in order S, M, L, XL, one harness invocation per scale. None needed `--resume`, and every scale exited with code 0. The results were committed after each scale: S `fee5251`, M `dd8ee8d`, L `17144b5`, XL `32a891c`.

### Run
| Scale | Wall time (local) | Configurations |
|---|---|---|
| S | 2026-11-27 14:08–14:42 (34 min) | 4 completed |
| M | 14:43–18:21 (3 h 38 min; M_cyclic 2 h 26 min) | 4 completed |
| L | 18:21–08:53 (14 h 32 min; L_cyclic 10 h) | 3 completed, L_cyclic infeasible (configuration time cap) |
| XL | 2026-11-28 08:53–17:31 (8 h 38 min; XL_cyclic 6 h 17 min) | 4 completed |

- Balanced power plan, tuned server (CLAUDE.md 11.1); `env.json` records each scale's invocation.
- **Correction (found in Phase 8): not every configuration ran on mains power.** The harness refuses to *start* on battery and records the power source before and after each configuration, but it does not watch the power source during a configuration. The Windows event log (Kernel-Power event 105, saved as `results/power_events.csv`) shows five stretches on battery. Each began when the battery reached 99–100 % and ended when it had fallen to 65–85 %:
  - **M_cyclic** (2026-11-27 16:35–17:51): the last 11 min of reads, all writes, most of the mixed phase.
  - **L_cyclic** (19:58–21:40 and 22:38–01:23): part of the closure build attempt and the RBAC build, part of the reads, part of the writes.
  - **XL_cyclic** (2026-11-28 11:55–12:59 and from 14:28): part of the reads, most of the mixed phase (Strategy A only).
  - **XL_diamond_heavy** (from 14:28): every phase, including the build attempts.
  - The other 12 configurations ran on mains power throughout. The before/after records in `load.csv` and `verify.csv` missed most of this: M_cyclic, for example, was on mains power at both ends.
- **The `git.dirty` flag in env.json is true** for every run. It comes from `git status --porcelain`, which lists untracked files. No tracked file under `secureaccess/`, `sql/`, `scripts/` or `tests/` changed between the harness commit `0a4afb4` and `32a891c`. So every scale ran on the committed harness; the flag reflects the untracked `report/` and `scripts/make_report_figures.py` and the results not yet committed.

### Correctness (results/tables/verification.md)
- **Oracle comparison:** 548,145 read-phase checks and 257,275 mixed-phase checks (including checks run while a write was pending) were compared with their oracle labels. **0 mismatches.**
- **No operation ended with status `error`.**
- **Full-state verification (`diff()` against a full rebuild):**
  - ok wherever it ran.
  - **Skipped** (build longer than the approved 1,800 s verification limit): closure at L_deep_narrow (build 1,833 s), L_diamond_heavy (2,008 s) and XL_shallow_wide (2,167 s). Their checks were still compared with the oracle.
  - **Not run:** RBAC at L_cyclic, because the configuration stopped at its time cap before the verify phase.
  - **Not built:** the five infeasible builds below.

### Infeasible results (measured; results/tables/infeasible.md)
- **Builds cancelled at the reduced 30-minute cap and rolled back.** Rows built are inserts into the derived table, counted from `n_tup_ins`:

  | Configuration | Strategy | Rows built | Rows/s |
  |---|---|---|---|
  | L_cyclic | closure | 27,814,562 | 15,452 |
  | XL_deep_narrow | closure | 29,475,333 | 16,375 |
  | XL_diamond_heavy | closure | 30,925,746 | 17,181 |
  | XL_cyclic | closure | 25,328,026 | 14,068 |
  | XL_cyclic | RBAC | 0 final rows; 1,538,808 rows staged in its temp tables | — |

- **L_cyclic configuration:** the 10 h configuration cap was reached during the 100:1 mixed ratio.
  - Data kept: reads, lookups and expands, writes, the 1000:1 ratio for A and RBAC, and RBAC's 100:1 ratio.
  - A's 100:1 ratio is partial (496 operations).
  - The 10:1 and 1:1 ratios, the consistency experiment, the plans and the verification did not run.
- No disk cap was reached.

### Recorded statuses other than ok (results, not failures)
- **Strategy A, XL_cyclic: `depth_limit`.**
  - The realized shortest paths in this graph reach 76 tuple edges, and the workload spreads its allows over all realized depths.
  - Checks whose path exceeds max depth 32 raise A's documented "exceeded max depth (result indeterminate)" error. A returned no wrong answers.
  - Reads: 855 of 3,000 checks (828 allows at depths 33–76, plus 27 denies whose search reached depth 32), and 60 of 75 expands.
  - Mixed phase: 980 checks.
- **Strategy A, XL_cyclic lookups:**
  - 1 returned an answer and 1 hit the depth limit.
  - 20 timed out at 30 s, and the remaining 128 were skipped after 20 timeouts (11.3.2).
- **Write timeouts (30 s), 11 in total.** Each timed-out "do" rolled back, so no undo was needed. In each configuration below, the timeouts are repetitions of one write:
  - Closure `remove_member` (delete-and-rederive): M_shallow_wide 2 of 3 repetitions, M_diamond_heavy 3 of 3, L_shallow_wide 1 of 3.
  - Closure `revoke_group_folder`: L_diamond_heavy 3 of 3 (a group's owner grant on a folder).
  - RBAC `remove_member` at L_cyclic: 2 different member pairs, both in repetition 3.
- **Mixed-phase write timeouts:** closure `remove_member` at M_diamond_heavy (1:1) and closure `revoke_group_folder` at L_diamond_heavy (1:1), one each.

### Totals (raw files)
| Phase | Operations | Statuses other than ok |
|---|---|---|
| reads (checks + lookups + expands) | 629,400 | depth_limit 916, timeout 20, skipped_after_timeouts 128 |
| mixed | 302,927 | depth_limit 980, timeout 2 |
| writes | 155,389 | timeout 11 |
| consistency | 412,920 | none |

### Analysis fixes found while checking the results (`secureaccess/analysis.py`)
- **verification.md:** counts are printed as integers. A `not_compared` column gives the checks that returned no answer, by status.
- **infeasible.md:** the columns now say what each time measures. `config_elapsed_s` is the time since the configuration started; for the RBAC row at XL_cyclic it includes the closure's 1,800 s attempt. The measured progress of each cancelled build is parsed from the raw detail: build time, cap and cap kind, rows built, rows per second and rows staged.
- **mixed.md and crossover.md:**
  - A sequence is ranked only when it is complete: it ran all of the profile's operations and none returned a status other than ok. This excludes L_cyclic A 100:1 (partial), the XL_cyclic A sequences (depth_limit), and M_diamond_heavy and L_diamond_heavy closure 1:1 (one write timeout each).
  - "Ranking changes" compares only the strategies complete at every ratio.
  - The crossover figure plots complete sequences only.
- `pytest`: **419 passed**.

### Known issues and limitations for the report
- **No closure or RBAC results at the infeasible builds** (L_cyclic closure; XL deep_narrow, diamond_heavy and cyclic closure; XL_cyclic RBAC). At XL_cyclic only Strategy A ran.
- **XL counts are reduced:** 1,000 checks × 3, 50 lookups, 25 expands, 25 write pairs per type, 1,002 mixed operations per ratio (approved).
- **Strategy A's latency percentiles at XL_cyclic** cover only the checks that completed (depth ≤ 32).

## 2026-11-27 — Phase 7 preparation: approved plan, build caps, oracle labels in the mixed phase

The user approved the Phase 7 plan with changes. The parameters are recorded in CLAUDE.md 11.3 and the `full` profile in `secureaccess/benchmark.py`.

### Planning measurements (planning estimates only, not results)
These numbers come from reduced probe runs at M and from sampling the closure size of 200 users at L and 20 at XL. They chose the caps and the reduced build caps, and they are not used as results anywhere.

| Scale | Closure rows | RBAC build | Strategy A: check / lookup |
|---|---|---|---|
| M | 0.77M–4.41M (0.16–0.94 GB); built in 44–632 s | 2–4 s | (full M estimate: about 3.3 h) |
| L | shallow_wide 4.2M, deep_narrow 33.4M, diamond_heavy 33.7M, cyclic 404M | 18–253 s | 2–6.3 ms / 15–70 ms; cyclic 649 ms / 17 s |
| XL | shallow_wide 32.8M, deep_narrow 306M, diamond_heavy 637M, cyclic not measured | 212–631 s; cyclic over 45 min | 2.5–6 ms / 14–84 ms; cyclic 5.6 s, every sampled lookup timed out at 30 s |

### Harness changes
- **Per-build caps** (`Profile.build_cap_overrides`): 30 minutes for the five builds projected far above their cap.
  - **Measuring a cancelled build:** a build cancelled by its cap is rolled back. The rows it had inserted are counted from `pg_stat_all_tables.n_tup_ins`, which also counts rows of rolled-back transactions. The count is read after a forced stats flush (`insert_counts`).
  - **What is recorded:** `load.csv` and `infeasible.csv` hold the elapsed time, the cap and its kind (standard or reduced), the rows built, the rows per second and the rows per table.
  - **RBAC staging:** RBAC's scratch tables are created before its build, so rows staged in them are counted too.
  - **Scope of the rows-built figure:** it covers the derived tables only; the staging counts are listed separately.
- **Oracle labels in the mixed phase:** every mixed-phase check is now compared with the oracle's answer for the state it ran on.
  - **Labels:** with no write pending, the label is the loaded-state label; while a write's "do" is pending, it comes from `Oracle.with_changes`, a cheap overlay of the changed nodes.
  - **Shortcut:** union-only rewrites are monotone, so a grant cannot turn an ALLOW into a DENY and a revoke cannot turn a DENY into an ALLOW. Those cases keep the loaded-state label without a search.
  - **Recording:** `mixed.csv.gz` gains the columns `expected`, `result`, `correct` and `phase=pending_write`.
  - **Before this change,** only the reads phase was compared.
- **Stopping the run:** after each configuration, `config_problems` scans its raw files. A check that disagrees with the oracle, an operation with status `error`, or a failed `diff()` stops the run without marking the configuration finished. Timeouts, depth limits, skips and caps do not stop it.
- **Analysis:** new `tables/verification.md`, which gives per configuration and strategy:
  - checks run, checks compared and mismatches, for the reads and mixed phases
  - the full-state verification status: `ok`, `skipped` (with the build time), `not built` (infeasible) or `n/a` for Strategy A
- **Verified on the benchmark database** (scratch output, tiny counts):
  - **M_cyclic with forced 20 s and 1 s caps:** both builds were cancelled and recorded. The closure had built 438,865 rows in 20.0 s (21,921 rows/s). RBAC had built 0 final rows in 1.0 s, with 84,851 membership rows staged. A then ran every phase.
  - **S cyclic and S diamond_heavy with all strategies:** 970 mixed checks per strategy were compared, 481 of them with a write pending, and there were 0 mismatches.

### Test results
- New `tests/test_phase7.py`:
  - the overlay oracle equals a rebuilt oracle (hypothesis)
  - pending labels equal an oracle of the changed graph, including checks aimed at each write
  - the `full` profile equals the approved plan
  - `insert_counts` counts rolled-back and cancelled inserts
  - the stop scan
- `pytest`: **419 passed**.

## 2026-11-24 — Before Phase 7: tuning, scoped RBAC revoke, analysis, caps and resume

The user approved Phase 6 and the following items.

### PostgreSQL tuning (user-approved; applied with `ALTER SYSTEM`)
- **Settings** (32 GB RAM): `shared_buffers = 8GB` (25 %), `effective_cache_size = 22938MB` (70 %), `work_mem = 64MB`, `random_page_cost = 1.1`.
- **Applied:** the last three took effect on reload.
- **`shared_buffers` needs a server restart, which needs administrator rights:** `Restart-Service -Name postgresql-x64-18` in an elevated PowerShell. It was handed to the user.
- **Harness guards:**
  - `env.json` now records every setting with its value, source, source file and pending-restart flag, plus any configuration-file entry the server has not applied.
  - The harness refuses to start while such an entry exists. `pg_settings.pending_restart` alone showed false for the pending `shared_buffers`, so the check also reads `pg_file_settings`.

### RBAC revoke scoped like the closure's (user request)
- **Finding:** the RBAC revoke did recompute more than Strategy B's. It rebuilt the *whole* flattened membership of every group reaching the removed edge, and every role of every affected permission. Strategy B examines only candidate pairs.
- **New revoke:** the candidates are (groups reaching N) × users(M) and (object nodes reaching N with no group in between) × roles(M), read from the stored assignments before the revoke. After the revoke, only those candidates are re-checked:
  - memberships: a walk over the group's userset nodes, plus an index probe for the candidate users' direct tuples
  - permissions: the object-node walk
  - candidates that no longer hold are deleted
- **Tests:**
  - All 37 RBAC tests pass, and the property test passes at 150 examples.
  - New test: `test_removing_one_of_two_membership_paths_keeps_flattened_role`.
  - Planted bug H (the re-check ignores nested groups) was caught only by a hand-written test at first, not by the property test at 25 examples. The new test also catches it: 2 failures + 2 errors.
  - Planted bug I (no candidate roles collected): 3 failures + 2 errors, including the property test.

### auto_explain off during timed passes
- Every timed connection, including the reads phase's own connections, asserts that `auto_explain` is not active.
- The plans phase, the only one that loads it in its own session, now runs after every timed phase of a configuration.

### `secureaccess/analysis.py` (pandas check)
- **Run:** `python -m secureaccess.analysis <dir>` writes Markdown tables and PNG figures from the raw CSVs only.
- **Coverage:**
  - checks with p50/p95/p99 and the spread across repetitions, broken down by allow/deny and by path depth
  - lookups and expands
  - writes, with rows touched
  - storage, split into heap and indexes
  - expressiveness
  - mixed workloads and the crossover ranking
  - consistency, load steps, environment and infeasible runs
- **Check:** it ran on `results/smoke/` (12 tables, 4 figures). pandas, NumPy and matplotlib all import and run under the current Smart App Control policy.

### CLAUDE.md
- New Section 11, "Approved decisions from review": the environment decisions (driver, tuning) and the Phase 6 decisions.

### Phase 7 run control (`secureaccess/runcontrol.py`)
- **`Guard`:** a per-configuration time cap and disk cap. A watchdog polls elapsed time and `pg_database_size` every 5 s and cancels the harness's backends when a cap is exceeded.
  - A build over its time cap or over the disk cap marks that strategy infeasible. Its tables are emptied and the other strategies continue.
  - Any later cap ends the configuration as infeasible. Partial data is kept, and the reason is written to `infeasible.csv`.
- **`TimeoutBudget`:** after 20 statement timeouts of one (phase, strategy, operation), the remaining operations of that kind are recorded as `skipped_after_timeouts`.
- **Resume:** `progress.json` records finished configurations, written atomically. `--resume` skips them, and a configuration that did not finish restarts from scratch. Without `--resume`, the harness refuses an output directory that already holds progress.
- **Per-scale overrides** of the operation counts (`Profile.scale_overrides`).
- **Verified on the benchmark database** (scratch output):
  - a 15 s time cap stopped S_cyclic in the mixed phase and recorded it
  - a disk cap 40 MB above the loaded size cancelled B's closure build at M_cyclic (89 MB), recorded B as infeasible and freed its space, while A and C ran every phase
- **Unit tests:** `test_runcontrol.py` (5 new).

### Test results
- `pytest`: **414 passed**.

### S smoke re-run with the tuned server (`results/smoke/`, replacing the untuned run)
- **Setup:** the user restarted PostgreSQL. `env.json` records `shared_buffers` 8 GB, `work_mem` 64 MB, `effective_cache_size` 22,938 MB and `random_page_cost` 1.1, all sourced from `postgresql.auto.conf`, with no pending restart. The machine was on mains power.
- **Run:** the `full` profile, all four shapes, all three strategies: 20 minutes (14:52–15:12), against 48 minutes untuned.
- **Statuses:** every operation's status is `ok`. Per configuration that is 54,000 reads, 12,600 writes and 24,030 mixed operations, plus 40,282–45,607 consistency events.
- **Correctness:** all 180,000 checks agreed with the oracle, and `diff()` was empty for B and C in every configuration. No cap was hit.
- **Analysis:** `analysis.py` regenerated `results/smoke/tables/` and `results/smoke/figures/`. For example, median check latency is 1.25–3.43 ms for A, 0.083–0.093 ms for B and 0.087–0.106 ms for C (`results/smoke/tables/checks.md`).

### Pending
- Done on 2026-11-27: the costs were measured and the Phase 7 proposal was sent and approved (see the entry above).

## 2026-11-17 — Phase 6: generator and benchmark harness

### Built
- **`secureaccess/generator.py`:** seeded, parameterized graphs. Four shapes × four scales (S ≈ 10³ … XL ≈ 10⁶ tuples), with group nesting depth, folder depth, fanout, cycle rate and multi-path rate as shape parameters. Bulk load with COPY.
  - **Composition** (documented in the module): users are 0.15·T, each in 2 groups; there are users/10 groups; folders carry ~0.05·T parent tuples, documents ~0.35·T; grants follow viewer/editor/owner = 70/20/10 %.
  - **Size:** actual tuple counts are 96–97 % of the target.
  - **Generation time:** XL generates in about 1 s.
  - **Safety:** `reset_bench` refuses any database other than `secureaccess_bench`.
- **`secureaccess/workload.py`:** deterministic workloads that are identical for every strategy.
  - **Checks:** 50 % allow and 50 % deny. Allows are spread round-robin over path depths, using the oracle's new `expand_with_depth`, so every realized depth is represented. Denies use the same sampled objects.
  - **Lookups and expands.**
  - **Write pairs:** each write is a "do" plus an "undo" that restores the current state. There are seven types: grant/revoke a user on a document, grant/revoke a group on a folder, add/remove a member, and move a document.
- **`secureaccess/benchmark.py`, plus `scripts/run_benchmarks.py`:** the Section 6 harness. Per configuration it runs these phases:
  - load and derive, with load times, storage per table split into heap and indexes, and the expressiveness metric
  - reads
  - plans
  - writes, recording latency and rows touched
  - mixed read:write ratios 1000:1, 100:1, 10:1 and 1:1
  - consistency, under READ COMMITTED and REPEATABLE READ
  - verification that B and C equal a full recomputation

  Profiles: `full` (the Section 6 numbers) and `smoke` (small counts).
- **`secureaccess/oracle.py`:** `expand_with_depth`, which returns users with their minimum depth in one 0-1 BFS.
- **Strategy C change (fairness).** The first smoke run showed RBAC grants costing several times Strategy B's: 15–30 ms against 3–15 ms at S. RBAC grants recomputed the affected part, while B inserts incrementally.
  - **Change:** RBAC grants now insert incrementally too.
    - `user_roles`: (users of M) × (groups reaching N).
    - `role_permissions`: (roles of M) × (object nodes reaching N with no group in between).
    - Users and roles of M are read from the stored assignments. Soundness and completeness are argued in `sql/rbac/010_graph.sql`.
  - **Result:** a small RBAC grant now takes ~2 ms.
  - **Revocations** still recompute.
  - **Verification:** all 37 RBAC tests pass, including the property test (`diff()` and exact counts after every mutation). Two planted bugs in the new code were caught:
    - F, ignoring ancestor groups: 4 failures + 3 errors
    - G, ignoring object ancestors: 9 failures + 1 error
- **Tests (26 new; 408 total):**
  - `test_generator.py`: determinism, size within ±10 %, type and namespace validity of every tuple, and per-shape structure (level counts, cycles only in `cyclic`, multi-path share). Each shape's S graph is also COPY-loaded into a rolled-back dev transaction, where A, B and C agree with the oracle on 200 checks.
  - `test_workload.py`:
    - `expand_with_depth` equals `min_depth`, on random graphs
    - checks are exactly 50/50, correct, deterministic and round-robin over depths
    - every write pair restores the state
    - harness helpers
    - errors are recorded as results (`depth_limit`, `timeout`, `error`)

### Decisions not specified in CLAUDE.md
1. **Write pairs.** Each write is followed by its inverse, executed through the same strategy, so all three derived stores stay valid between strategies without reloading. A revoke-and-re-grant leaves one revoked history row behind; current state is unchanged.
   - **If an undo fails** (e.g. a timeout), it is retried once without a timeout. A second failure aborts the configuration, because the state would then be inconsistent.
2. **Seven write types.** Grants and revokes appear in two forms each (user → document, and the amplifying group → folder), plus add/remove member and move document. Moves use single-parent documents, so one move restores them.
3. **Check targets:** 70 % documents and 30 % folders, with viewer/editor/owner = 60/25/15 %. `group#member` checks are not in the check workload.
4. **Lookups and expands** (500 each in `full`) are benchmarked as well. Section 6 lists only checks, but these are interface operations; their results are recorded as sizes.
5. **Reads are interleaved.** Each repetition opens one connection per strategy (warm-up of 500 checks each). The workloads then run in blocks of 250 operations, cycling through the strategies in an order rotated per block.
   - **Why:** consecutive passes of the same 400 checks varied up to 2.6× on this machine (hybrid CPU, Balanced power plan, background load). Interleaving makes such drift affect every strategy alike.
6. **Mixed workload:** 2,002 operations per ratio and strategy. Write slots alternate the "do" and the "undo" of a pair, so reads run against the changed state between them.
7. **Consistency experiment.** A probe user gets a direct grant, which is the only path. The reader checks it in a loop inside one transaction at the given isolation level, while the writer revokes and commits after ⅓ of the run. Every check is recorded with its start and end time, plus one check in a new transaction afterwards.
8. **Plans** are captured with *session-level* `auto_explain` (`LOAD`, then `SET auto_explain.*`), which records the nested statements inside the functions. No server configuration is changed.
9. **Connections and timeouts:**
   - autocommit, one transaction per operation
   - `prepare_threshold = 0`, so server-side prepared statements are used from the first call
   - `statement_timeout` 30 s per operation and 1 h for building derived state
   - timeouts, depth limits and errors are recorded as statuses
10. **Environment guard.** The harness refuses to start on battery power (`--allow-battery` overrides this and is recorded). Before and after every configuration it records the power source, power plan, CPU load and free commit memory.
11. **Output format:** the per-operation files are gzip-compressed CSV (`.csv.gz`, about 10× smaller); the summary files are plain CSV.
12. **Loaded tuples are valid from a fixed past timestamp** (2000-01-01), so later revocations never conflict.

### Gate: smoke benchmark at S (`results/smoke/`)
- **The run:** the `full` profile at scale S, all four shapes and all three strategies, on mains power. It took 48 minutes, 21:36–22:24.
- **Recorded environment (`env.json`):** the psycopg pure-Python driver, git `09fe91f` plus the uncommitted Phase 6 code (this commit). The output was compressed afterwards, losslessly, with row counts re-verified.
- **Completeness:** every configuration completed for every strategy.
  - Per configuration: 54,000 reads, 12,600 writes, 24,030 mixed operations and 18,880–22,687 consistency events.
  - **Every operation's status is `ok`**: no timeouts, no errors, no depth-limit failures.
- **Correctness during the benchmark:** all **180,000 checks agreed with the oracle**. Every write pair's undo succeeded, and after every configuration `diff()` was empty for B and C.
- **Consistency:** READ COMMITTED readers saw no ALLOW in any check that started after the revoke committed, for all strategies. REPEATABLE READ readers saw ALLOW until their transaction ended. A new transaction saw DENY.
- **Exploratory medians** (smoke data, not for the report; the environment caveats below apply):

| Configuration | Check C / B / A (ms) | Lookup C / B / A (ms) |
|---|---|---|
| shallow_wide | 0.10 / 0.10 / 2.2 | 0.30 / 0.21 / 3.3 |
| deep_narrow | 0.15 / 0.14 / 4.4 | 1.3 / 0.9 / 37 |
| cyclic | 0.14 / 0.13 / 6.5 | 1.2 / 0.9 / 281 |
| diamond_heavy | 0.14 / 0.13 / 3.9 | 0.9 / 0.7 / 27 |

- **Realized check depths at S:** shallow_wide 1–4, diamond_heavy 1–8, cyclic 1–11, deep_narrow 1–13. deep_narrow's possible maximum is 25, but at S the grants are dense enough that the nearest granted ancestor is close.

### Known issues / decisions needed before Phase 7
- **Measurement environment.**
  - The CPU (Intel Core Ultra 7 258V) is hybrid, with performance and efficiency cores. The power plan is Balanced, and background CPU load ranged from 17 to 82 % during the run.
  - Consecutive passes of the same checks varied up to 2.6×.
  - Switching to the "Best performance" power mode and closing heavy applications would reduce this. It is a system setting, so it is the user's decision.
- **PostgreSQL server configuration** is at its defaults: shared_buffers 128 MB, work_mem 4 MB, effective_cache_size 4 GB, jit on. Keeping or tuning them is the user's decision (CLAUDE.md rule 6).
- **L/XL feasibility.**
  - Strategy B's closure at L is expected to be very large; the review graph gave ~315 rows per tuple.
  - Building the oracle and workload in Python at XL needs time and memory.
  - Section 6 allows fewer checks for XL only. Phase 7 needs per-scale budgets.
- **Driver:** latencies include the pure-Python psycopg driver's overhead.
- **Smart App Control once blocked a compiled pandas module** (`pandas._libs.window.indexers`). Later imports worked, so the blocks appear intermittent. This is a risk for Phase 8's `analysis.py`.
- **Strategy A in the cyclic shape:** lookups take 281 ms at S. This is the expected cost of UNION dedupe over (node, depth) on cycles, measured in the Phase 3 review.

### Test results
- `pytest`: **408 passed** in 153 s.
- **Gate:** the smoke benchmark at scale S completes for all strategies (above).

## 2026-11-17 — Phase 5 follow-up: psycopg driver selection

**Decision (user, 2026-11-17):** use psycopg's **pure-Python implementation**, rather than change Windows Smart App Control, which blocks the compiled module of `psycopg[binary]`.

**Built:**
- **`secureaccess/driver.py`:** runs when the `secureaccess` package is imported, before psycopg is first imported.
  - Loads `.env`.
  - Defaults `PSYCOPG_IMPL=python`.
  - Prepends `PG_BIN_DIR` (default `C:\Program Files\PostgreSQL\18\bin`, which holds PostgreSQL's own `libpq.dll`) to *this process's* PATH. Nothing system-wide changes.
  - If psycopg was already imported with a different implementation, it raises instead of running on the wrong driver.
  - `active_implementation()` returns the psycopg version, the implementation and the libpq version, for `results/env.json`.
- **Import order:** `tests/conftest.py` and `scripts/create_databases.py` now import `secureaccess` before psycopg.
- **Docs:** `.env.example` documents `PSYCOPG_IMPL` / `PG_BIN_DIR`; the README setup explains the default and how to switch back to the compiled driver (`PSYCOPG_IMPL=binary`).
- **Tests (2 new):**
  - the configured driver is the active one
  - an earlier mismatched import fails loudly (run in a subprocess)

**For Phase 6/7:**
- The benchmark harness must record `driver.active_implementation()` in `results/env.json`.
- The report must state that client-side latencies include the pure-Python driver's overhead.
- That overhead applies equally to every strategy, but it shifts absolute numbers.

**Test results:**
- `pytest` passes, **382 passed**, from a fresh shell with no driver variables set.
- `check_connection.py`, `migrate.py` and `create_databases.py` also run unmodified.

## 2026-11-17 — Phase 5: Strategy C (RBAC baseline)

### Built
- **`007_rbac.sql`:** the RBAC0 tables.
  - `rbac.roles (role_kind 'group' | 'user', source_id)`, with an FK to `entities`.
  - `rbac.permissions (action, object_type, object_id)`, with FKs to `entities` and `namespace_relations`.
  - `rbac.user_roles` and `rbac.role_permissions`.
  - Indexes for every access path: `permissions_object_uq`, `role_permissions_pk`, `role_permissions_permission_ix`, `user_roles_pk`, `user_roles_role_ix`, `roles_source_uq`.
- **`sql/rbac/010_graph.sql`:** the graph-to-RBAC mapping and its maintenance machinery.
  - Strategy C's own copies of the edge functions.
  - The affected-set collection, the desired-state computation, and applying the difference.
  - `rbac.diff()` and `rbac.stats()` (the expressiveness metric).
- **`sql/rbac/020_api.sql`:** `check`, `lookup`, `expand`.
  - Objects use the classic RBAC0 join: permission → role_permissions → user_roles.
  - Group membership is answered from `user_roles`.
  - Same undefined-relation error as A and B.
- **`sql/rbac/030_mutations.sql`:** `grant_tuple`, `revoke_tuple`, `add_member`, `remove_member`, `move_object` and `rebuild()`. Each returns `(tuples_inserted, tuples_revoked, rbac_inserted, rbac_deleted)`.
- **`secureaccess/adapters/rbac.py`:** `RbacAdapter`, which also offers `rebuild()`, `diff()` and `stats()`, plus the `RbacStats` dataclass.
- **`MutationResult`:** its fields `closure_inserted` / `closure_deleted` are renamed `derived_inserted` / `derived_deleted`. They mean closure rows for B, assignment rows for C, and `None` for A. The SQL column names are unchanged.
- **Seed:** `seed.py` now always reconciles both derived stores (`rebac_closure.rebuild()` and `rbac.rebuild()`). Both apply only the difference, so this is a no-op when nothing changed. Before, the closure was rebuilt only when seed tuples were added, which would never have built the RBAC state of an existing seed.
- **Test cleanup** also removes the test entities' RBAC rows.
- **Test refactor:** the scenario verification moved from the closure test into the shared `tests/scenario_check.py`, used by B and C.
- **Tests (37 new; 380 total):**
  - `test_rbac_handbuilt.py`: every hand-built scenario, via `rebuild()` and via incremental grants. The hand-built expectations hold, the results equal the oracle on every triple, and `diff()` is empty.
  - `test_rbac_mutations.py`:
    - hand-derived exact assignment counts: CLAUDE.md's "document into a shared folder" example, nested-group flattening, a **cyclic** group pair, revoking one of two paths and then the last one, and a move
    - READ COMMITTED enforcement and a concurrent-maintainer regression test
    - staleness after raw writes, `rebuild()` removing extra rows and unused catalogue rows, and `rebuild()` being safe for REPEATABLE READ readers
    - the current-state-only API
    - the seed mapping and its expressiveness counts
  - `test_rbac_property.py`: the shared `modeltest` harness (random graphs including cycles, diamonds and the odd FK-valid tuple shapes). After **every** committed mutation:
    - the results agree with the oracle
    - `diff()` is empty
    - the reported assignment counts equal the observed change
    - the tuple counts equal the model

### The mapping
- **Roles:** one per group, plus a singleton role per user who holds a direct grant.
- **`user_roles(g)`:** every user reachable from `group:g#member` (nested groups flattened).
- **`role_permissions`:** role(g) holds permission P (an object node `type:id#action`) when P reaches `g#member` by a path with no group node in between. A singleton role(u) holds P when P reaches u with no group node at all.
- **Exactness:** every path from P to u is either group-free (a singleton role) or has a first group K, whose prefix and suffix are exactly these two assignments. So `check` = `user_roles ⋈ role_permissions` equals the oracle on the full union-only model, cycles included. The argument is in the SQL header.
- **What gets expanded:** folder inheritance and the editor/owner implications end up in `role_permissions`.
- **Seed example:** 2 group roles (engineering, hr), 1 singleton role (Gaurav, who owns Project Alpha), 6 permissions in use, 4 `user_roles` rows and 8 `role_permissions` rows. The hand derivation is in the test docstring.

### Decisions not specified in CLAUDE.md
1. **Singleton roles for direct user grants.** RBAC0 has no direct user-to-permission assignment, so a user's direct grant needs a role of their own. These roles count in the expressiveness metric.
2. **Group membership is answered from `user_roles`.** Groups are roles, not permissions, so `group#member` has no permission rows.
3. **Every folder/document relation is an action, including `parent`.** The FK-valid odd shapes (for example `document#parent@user`) give users a `parent` permission, as in the oracle.
4. **Maintenance recomputes, rather than deleting and re-deriving.** A tuple edge N → M can change only two things:
   - the flattened membership of the groups that reach N
   - the roles of the object nodes that reach N without passing a group

   Each mutation recomputes exactly those from the tuples and makes the stored assignments equal to them (EXCEPT-based delete, then insert). Because every affected part is recomputed from scratch, cycles need no special handling, and there is no path counting.
5. **My reading of "mutations operate on the RBAC tables directly" (CLAUDE.md 4.6).**
   - Each mutation applies its changes straight to the RBAC tables, in the same transaction, rather than leaving them to a rebuild.
   - It reports the real assignment rows written.
   - Like Strategies A and B, it also writes the shared tuple. That is the source of truth RBAC needs to know what to remove when one of several paths is revoked.
6. **Write-cost counting:** the counts cover assignment rows only (`user_roles` + `role_permissions`), including a new singleton role's self-assignment. Catalogue rows (`roles`, `permissions`) are created on first use and not counted; `rbac.stats()` reports them.
7. **Catalogue cleanup only in `rebuild()`.** Incremental maintenance never deletes roles or permissions. `rebuild()` removes unused ones, so `stats()` is canonical only right after a rebuild.
   - This was found during the planted-bug check: a planted bug created singleton roles that outlived its restoration.
8. **Foreign keys only on the catalogue.** The two assignment tables have none, matching the closure table (derived data written only by the maintenance code). This keeps write costs comparable.
9. **Same patterns as Strategy B:**
   - explicit procedures, not triggers
   - one transaction-scoped advisory lock (a different key) and READ COMMITTED for writers
   - session temp tables (`pg_temp.rbac_*`) for the recomputation, analyzed once they hold 1000 rows or more
   - `move_object` grants the new parent before revoking the old ones
10. **`rebuild()` is not batched:** RBAC assignments are per role, not per user, so they are much smaller than the closure.

### Known issues / limitations
- **Current state only.** Historical checks come from Strategy A.
- **Global write serialization**, as in Strategy B.
- **Stale after other writes:** the RBAC tables are stale after raw tuple writes or other strategies' mutations until `rbac.rebuild()`.
- **One relation per group:** the role of a group stands for `group#member`, which assumes groups have exactly one relation. That is true for the configured namespace.
- **Not performance-tuned yet.**
  - Affected groups and affected object nodes are found by two separate reverse walks from the same node.
  - Each affected node's forward walk is recomputed in full.
  - Phase 6 will measure both.
- **Planted-bug result A is not a test gap.** A planted variant that computes the affected sets *after* the revoke passed every test. With this namespace every tuple contributes at most one edge N → M, and a path reaching N never uses N's own outgoing edge, so the two orders are equivalent. Computing the sets before the revoke is the order that stays correct for tuples contributing several edges; this is documented in the SQL.
- **Environment, needs a decision before Phase 6.**
  - Since about 19:32 on 2026-11-17, Windows **Smart App Control blocks psycopg's compiled module** (`psycopg_binary/pq.cp314-win_amd64.pyd`), per the Code Integrity log.
  - All Phase 5 runs used psycopg's pure-Python implementation instead, with PostgreSQL's own `libpq.dll`. That was set per command (`PSYCOPG_IMPL=python`, PostgreSQL's `bin` on `PATH`) and not saved in the project.
  - Correctness is unaffected. Client-side latency is not: Phase 6/7 timings would include the pure-Python driver's overhead.
  - I did not change any security setting.

### Test results
- `pytest`: **380 passed** in 172 s (pure-Python psycopg driver; see above).
- `test_rbac_property.py` passed at **150 examples**.
- **Gate:** 100% agreement with the oracle on current-state checks, plus incremental state equal to the full mapping, after every mutation of random sequences including cycles.
- **Planted-bug check** (scratch; real definitions restored and re-migrated; dev seed reconciled afterwards). Each planted bug was run against the RBAC tests:

| Planted bug | Result |
|---|---|
| B: nested groups not flattened | 9 failures |
| C: permission walk not stopping at the first group (over-assignment that still answers every check correctly) | 3 failures: exact counts, seed expressiveness, property counts |
| D: affected permissions limited to the changed node | 10 failures + 1 error |
| E: stale `role_permissions` never deleted | 5 failures + 2 errors |
| A: affected sets computed after the revoke | 0 failures: equivalent here (see Known issues) |

- **Clean state:** dev and bench were verified afterwards. dev holds only the seed, `diff()` is empty for B and C, and the live functions match the files on disk. bench is empty.

## 2026-11-16 — Out-of-memory investigation (follow-up to the Phase 4 review)

**Conclusion:** the two out-of-memory failures were caused by system-wide commit exhaustion on the laptop, not by PostgreSQL or this project's SQL. Nothing in the code needs to change. Phase 7 needs an environment check.

**Evidence:**
1. **PostgreSQL's own dump shows a small backend.** On out-of-memory, PostgreSQL writes the failing backend's memory contexts to its server log (`data/log/postgresql-2026-11-12_000000.log`).
   - At 16:50:02 (`diff()`) the backend held **45.6 MB** in total; at 16:55:08 (cyclic `rebuild()`) it held **19.8 MB**.
   - Both failed on routine allocations of 8 MB or less.
2. **Windows diagnosed a low-memory condition just before each failure.** The Resource-Exhaustion-Detector (System log, event 2004) fired at 16:49:54 and 16:55:00, eight seconds before each failure.
   - The page file had grown to its maximum, giving a 127.6 GB commit limit, and committed memory was at that limit.
   - The top consumers it named were explorer.exe (**9.1 GB**), dwm.exe (1.7 GB) and chrome.exe (1.6 GB). PostgreSQL was not among them.
   - explorer.exe was restarted at 16:56:13 and now uses about 0.8 GB.
   - The page file's peak *usage* since boot is only 5.2 GB, so most of the ~127 GB was committed without ever being touched.
   - What committed the rest cannot be determined after the fact: Windows lists only the top three processes, and commit that belongs to no process isn't itemised.
3. **Monitored re-runs showed no growth from PostgreSQL.** A monitor (scratch script) sampled, every 10 s: committed memory, the sum of all processes' private bytes, every postgres process (mapped to its `pg_stat_activity` entry) and the power source.

| Run | Committed memory | Not attributed to any process | All postgres processes | Largest backend | explorer.exe | Result |
|---|---|---|---|---|---|---|
| Quarter scale, full sequence (2 min) | 42.5–43.3 GB | 12.5–12.8 GB | ≤ 82 MB | 46 MB | 0.74–0.84 GB | no error |
| Full acyclic, the exact sequence that failed (56 min) | 38.7–44.3 GB | 11.9–12.8 GB | ≤ 122 MB | 86 MB | 0.78–0.91 GB | no error; every `diff()` empty |

The full-scale run included the rebuild, the 4.86M-row root-folder grant, the folder move and three full `diff()`s. The laptop was on battery throughout, with no standby gaps.

**Timings from that run (exploratory, on battery):**
- rebuild: 403 s
- root-folder grant: 1,141 s (4,858,017 rows inserted)
- nested-edge revoke: 3.1 s
- folder move after the grant: 101 s (stale closure statistics inside one transaction; see the previous entry)
- `diff()`: 240–747 s

**For Phase 7:**
- The benchmark harness should record free commit memory, the power source and standby events before and after each configuration.
- It should refuse to start, or flag the configuration, when free commit is low or the machine is on battery.
- An out-of-memory failure is recorded as a result *with* this context, so an environmental failure is not mistaken for a strategy's cost.

## 2026-11-16 — Phase 4 review fixes

The review raised three findings. Findings 1 and 2 were confirmed and are fixed, each with a regression test that fails on the committed Phase 4 code. Finding 3 did not reproduce when re-measured carefully. The batched rebuild is kept anyway, because it bounds memory.

All measurements below are **exploratory**: random graphs from a scratch generator, each run in a rolled-back transaction in `secureaccess_dev`, usually one run each. They are not benchmark results and not for the report. **Caveat:** the Windows event log shows the laptop entering Modern Standby several times during the long runs, plus power-source changes. One full-scale rebuild measured 11,694 s of wall clock (its other runs took 582–599 s). The full-scale timings are therefore unreliable. The correctness checks are not affected: every `diff()` taken after a mutation was empty, at every scale.

**Graphs.** "Quarter": 500 users, 50 groups (40 nesting edges), 125 folders, 1,250 documents; 3,631 tuples; 497,179 closure rows. "Full": 2,000 users, 200 groups (150 nesting edges), 500 folders, 5,000 documents; about 14,620 tuples; 4,595,338 closure rows with acyclic group nesting, 5,314,303 with cyclic.

### 1. `rebuild()` was not MVCC-safe (confirmed bug, fixed)
- **Problem:** it used `TRUNCATE`. A REPEATABLE READ reader whose snapshot predated the rebuild saw an **empty** closure and was denied everything. `TRUNCATE` also takes an ACCESS EXCLUSIVE lock.
- **Fix:** `rebuild(p_batch_size integer DEFAULT 100)` now applies the difference to a full recomputation, one batch of users at a time: it inserts missing rows and deletes extra ones in one statement per batch, then deletes rows whose `user_id` is not a user. It returns the real changes, `(deleted, inserted)`.
- **Same pattern elsewhere:** `compute_full(integer)` and `diff(integer)` are batched too, and `diff()` also reports `extra` rows for non-users.
- **Signature cleanup:** the old no-argument signatures are dropped by the repeatable scripts. `seed.py` detects the closure through `rebuild(integer)`. Calls with no argument still work.
- **Regression tests:**
  - `test_rebuild_is_safe_for_repeatable_read_readers`, which fails on the old code.
  - `test_rebuild_removes_extra_rows`.
  - `test_raw_writes_leave_closure_stale_until_rebuild`, which now asserts `rebuild() == (0, 1)`.

### 2. Revocations with large candidate sets were pathologically slow (confirmed defect, fixed)
The rederivation (DRed step 3) went through four versions. Only the last is committed.

| Version | What it did | Measured |
|---|---|---|
| Phase 4 (committed) | For every candidate, scanned the candidate set D | 137 s for one nested-group revoke at quarter scale |
| v1 (never committed) | Set-based, recursing over (user, node) pairs | nested edge ~6 s; folder move ~96–110 s (quarter) |
| v2 (never committed) | One CTE statement: base facts, reachability among candidate *nodes*, flat joins | the nested-edge revoke **hit the 1,500 s timeout** at quarter scale (144,265 candidates) and at full acyclic |
| final | v2's algorithm, staged in analyzed temp tables | table below |

- **Root cause of v2:** CTEs carry no column statistics.
  - The planner estimated multi-column joins between CTEs at about 1 row. For example, `kept` was estimated at 1 row and is actually 122,143 rows.
  - On those estimates it chose a quadratic nested-loop anti-join (traced with session-level `auto_explain`).
  - Every individual CTE took 10 s or less.
- **Final version:**
  - D, its distinct nodes, their new-graph edges, the base facts and reachability are staged in session temp tables (`pg_temp.rc_*`).
  - Each table is ANALYZEd when |D| ≥ 1000.
  - Each step is planned only after that (dynamic `EXECUTE`).
  - The final delete uses `EXCEPT`, a set operation, so it is never a per-row loop.
  - The correctness argument (R equals the least fixpoint) is in the SQL header.
- **Candidates are now computed without probing the closure:** D = ancestors(N) × users(M), with no join against the closure.
  - Every such pair is a closure row: u reaches A through N → M in the old graph.
  - This removes step 1's dependence on the closure table's statistics. A stale estimate right after a load had turned that probe into a quadratic plan as well.
- **After the fix (exploratory; full-scale numbers carry the standby caveat):**

| Operation | Quarter | Full, acyclic | Full, cyclic |
|---|---|---|---|
| remove nested group edge | 3.1 s (22,122 rows deleted) | 10.3 s (9,602) | 1.2 s (23,591) |
| move folder #5 | 1.1 s (+8,022 / −5,563) | 22.0 s (+174,155 / −19,597) | 7.6 s (+15,187 / −0) |
| move a document | 46 ms | 372 ms | 208 ms |
| remove a user from a group | 23 ms | 325 ms | 61 ms |

- **Cost for small revokes:** about 4–5 ms instead of about 2 ms, measured as a noisy median on a 5-entity graph. This is the staging overhead.
- **Regression tests:**
  - `test_large_revoke_with_large_rederived_set_is_fast`: 30,040 candidates, half of them rederived. It fails with a 30 s statement timeout on the committed code and passes on the new code.
  - `test_revoke_scratch_tables_are_reset_and_bounded`.

### 3. "The full rebuild is several times slower than per-user work" (not reproduced)
- **The review's claim:** on the full graph, the single all-users query timed out after 300 s, against an estimated ~99 s of per-user work.
- **Re-measurement:**
  - Same full acyclic graph, computation only, one run each.
  - The machine was kept awake for this measurement; the earlier runs were not.
- **Result:**
  - The committed single query took **280 s** with a backend peak of **470 MB** private memory.
  - The batched `compute_full(100)` took **258 s** with a peak of **49 MB**.
  - Speed is about the same. The real gain is bounded memory: the single query's memory grows with the whole closure.
- **Why the earlier claim may have been wrong:** the earlier 300 s timeout may also have been distorted by standby. That can't be verified after the fact.
- **End-to-end rebuild** (computation plus writes):
  - quarter: 23–43 s across all runs in this session
  - full acyclic: 582 s and 599 s, plus the 11,694 s standby-affected run
  - full cyclic: 351 s and 774 s, plus one out-of-memory failure (below)
  - So at full scale, writing about 4.6M rows costs more than computing them.

### Decisions not specified in CLAUDE.md
1. **Scratch tables for the rederivation are session-level temp tables, not `ON COMMIT DELETE ROWS`.**
   - The commit-time truncate of 5 tables and 2 indexes cost about 5 ms per revoking transaction on this machine.
   - Each call empties the tables with `DELETE`, which writes nothing to the catalog.
   - Once their total size exceeds 8 MB they are `TRUNCATE`d, because autovacuum never processes temp tables.
   - The first revoke in a session creates them.
2. **ANALYZE threshold:** the staged tables are analyzed only when |D| ≥ 1000. Below that, even a quadratic plan is about 10⁶ steps.
3. **Rebuild and diff batch size:** 100 users by default.
4. **D is the product ancestors × users,** relying on the closure being complete, which is the invariant every test asserts through `diff()`.

### Known issues / open items (input for Phase 6/7)
- **Out of memory, twice in one run, cause not identified.**
  - The final `diff()` at full acyclic scale, after a 4.86M-row grant had doubled the closure inside the same transaction.
  - The full cyclic `rebuild()`, which had succeeded in the previous run.
  - At the end of that run the machine had **0.3 GB of free commit memory out of 127.6 GB**.
  - Not reproduced since: the batched computation's backend peaks at 49 MB at full scale, and at 35 MB for rebuild and diff at quarter scale.
  - This must be understood before the L/XL runs.
- **Power state:** standby and power-source changes invalidate long timings. Phase 7 needs the machine on AC power and kept awake, and the harness should record that state.
- **Grant amplification:** granting a root folder's viewer to one group inserted **4,858,017 closure rows in 918 s** (full acyclic; grant code unchanged by these fixes). At quarter scale it inserted 50,631 rows in 2.5 s.
  - In the same transaction a later 196-row document move took 73 s, because the closure statistics were stale. That is a measurement artifact; the methodology requires ANALYZE after loads.
- **Statistics after loads:** maintenance statements still join the closure, so a closure that grew by orders of magnitude without ANALYZE can get bad plans. The regression test ANALYZEs after its load, as the methodology does.
- **`diff()` is slow at full scale:** 228–646 s, standby-affected. It is a test tool, not a benchmarked operation.
- **Closure size:** about 4.6M rows (acyclic) and 5.3M rows (cyclic) for about 14.6k tuples, which is about 315–365 rows per tuple. At the planned L (10⁵ tuples) and XL (10⁶ tuples) scales, Strategy B on graphs of this shape may be infeasible. If so, that is a result to record.
- **Development database bloat:** rolled-back scale runs left the dev closure at 1.6 GB on disk, which once slowed the property test from 5.3 s to 70 s. A `VACUUM FULL` brought it back to 48 kB.

### Test results
- `pytest`: **343 passed** in 73 s. That is 4 new tests; the existing rebuild-count test was updated.
- `test_closure_property.py` passed at **150 examples**.
- Dev and bench were verified clean afterwards:
  - dev holds only the seed (9 entities, 8 tuples, 11 closure rows, `diff()` empty); bench is empty
  - the live functions match the files on disk
  - only the new `rebuild(integer)`, `compute_full(integer)` and `diff(integer)` signatures exist

## 2026-11-04 — Phase 4: Strategy B (materialized closure)

### Built
- **`006_closure.sql`:** `rebac_closure.closure(user_id, permission, object_type, object_id)`.
  - PK `closure_pk`: serves `check` (exact probe) and `lookup` (prefix `user, permission, type`).
  - `closure_object_ix (object_type, object_id, permission, user_id)`: serves `expand` (index-only) and the maintenance reads of "users of a userset".
- **`sql/rebac_closure/010_graph.sql`:** the graph primitives over current state (`_edges`, `_reverse_edges`), plus:
  - `_tuple_edges`: the edges one tuple contributes under the namespace rules.
  - `_ancestors`: unbounded reverse reachability, UNION over nodes.
  - `_users_of`
  - `compute_full()`: a reverse search per user, UNION over (user, node).
  - `diff()`
- **`sql/rebac_closure/020_api.sql`:** `check`, `lookup`, `expand` as index probes, with the same undefined-relation error as Strategy A.
- **`sql/rebac_closure/030_mutations.sql`:** `grant_tuple`, `revoke_tuple`, `add_member`, `remove_member`, `move_object`, `rebuild()`. Every mutation returns `(tuples_inserted, tuples_revoked, closure_inserted, closure_deleted)`.
- **`sql/core/010_tuples.sql`:** a new repeatable directory, applied first. It holds the shared tuple writes `public.tuple_grant`, `public.tuple_revoke` and `public.lock_object`. Strategy A's mutations now call these, with behavior unchanged and all Strategy A tests passing.
- **`secureaccess/adapters/closure.py`:** `ClosureAdapter`. Its historical methods raise `NotImplementedError`; it also offers `rebuild()` and `diff()`.
- **Seed:** after adding tuples, `seed.py` runs `rebac_closure.rebuild()`. Test cleanup also deletes the test entities' closure rows.
- **Tests (35 new; 339 total):**
  - `test_closure_handbuilt.py`: for every scenario, a full rebuild and incremental grants both match the hand-built expectations and the oracle on every triple. Incremental grants also give `diff()` = ∅.
  - `test_closure_mutations.py`: hand-derived exact closure counts (folder inheritance, revoking one of two paths then the last one, the **mutual-support cycle**, diamond, move), READ COMMITTED enforcement, a **concurrent-maintainer** regression test, staleness after raw writes plus `rebuild()`, the current-state-only API, and seed consistency.
  - `test_closure_property.py`: random mutation sequences, committed, including cycles. After **every** mutation:
    - `diff()` is empty, i.e. incremental equals rebuild
    - the reported closure counts equal the observed change (exactly; for `move`, the net change)
    - tuple counts and the database's active tuples equal the model
    - expand on every node, plus sampled check and lookup, equal the oracle
  - `tests/modeltest.py`: the harness shared by both strategies' property tests, factored out of Phase 3.

### Decisions not specified in CLAUDE.md
1. **Maintenance mechanism: explicit procedures, not triggers**, used for every mutation. Justification:
   - Calls return exact closure counts directly.
   - `public.relationship_tuples` is shared, so a trigger would make Strategy A's writes pay for closure maintenance and distort its write benchmarks.
   - Bulk loads call `rebuild()` once.
   - Cost: writes that bypass these functions leave the closure stale until `rebuild()`. A test demonstrates this.
2. **Grant: incremental insertion** of ancestors(N) × users(M) for each edge N→M the new tuple contributes. Ancestors are computed on the new graph; users(M) come from the closure. Completeness argument: take the *last* new edge on a simple path (written in the SQL header).
3. **Revoke: scoped delete-and-rederive (the DRed approach). No path counting.**
   - The candidates D are ancestors(N) × users(M), computed on the **old** graph before revoking.
   - R is the least fixpoint, on the new graph, of facts in D supported by a user edge or by a fact *outside* D (or already rederived). Pairs that only support each other around a cycle are therefore removed.
   - Physically only D \ R is deleted. Rederived rows are never deleted and re-inserted, so `closure_deleted` is the net removal and a revoke inserts nothing.
   - The overdelete step is logical; nothing is written for it.
4. **`move_object`:** it grants the new parent *before* revoking the old ones, so rows supported by both parents aren't churned. Counts are summed, which is why the property test checks the net change for moves.
5. **Concurrency: closure writers are globally serialized.**
   - Every closure writer, including `rebuild()`, takes one transaction-scoped advisory lock and must run at **READ COMMITTED**; other levels raise SQLSTATE 25000.
   - Without the lock, two concurrent maintainers can each miss the other's uncommitted rows and lose derived facts. The regression test `test_concurrent_maintainers_do_not_lose_rows` covers this.
   - This serialization is a real cost of Strategy B.
6. **Closure scope:** every relation of every type, including `group#member`. That makes it also the transitive group-membership closure that maintenance relies on. No separate intermediate closure was needed.
7. **No depth limit for Strategy B:** the closure holds the exact, unbounded semantics, which is the oracle's. On graphs deeper than `rebac_cte.max_depth`, Strategy A raises SQLSTATE 54000 where B answers.
8. **No foreign keys on the closure:** it is derived data, produced only from FK-valid tuples.
9. **Shared tuple writes moved to `sql/core/`**, so Strategy B doesn't depend on the `rebac_cte` schema. The repeatable order is core → rebac_cte → rebac_closure → rbac.
10. **Strategy B keeps its own current-state copies of the edge functions**, rather than calling `rebac_cte`'s, for independence and simpler predicates.

### Known issues / limitations
- **Current state only.** Historical checks come from Strategy A.
- **Global write serialization.** Closure writes cannot run in parallel.
- **Sharing with Strategy A:** in a shared database, Strategy A's mutations (and any raw tuple write) do not update the closure. Benchmarks must use one strategy's write path per load, and `rebuild()` after bulk loads.
- **Not performance-tuned yet.** The size of the candidate set D can be large: revoking a group's grant on a root folder gives users(group) × descendants. This is measured in Phase 6.
- **Rebuild algorithm:** `compute_full()` runs one reverse search per user. That's simple, but not the fastest possible rebuild, for example one that collapses each strongly connected component first.

### Test results
- `pytest`: **339 passed** in 104 s.
- `test_closure_property.py` also passed at **150 examples**.
- **Gate:** 100% oracle agreement after random mutation sequences including cycles, and incremental equals rebuild after every mutation.
- **Planted-bug check** (scratch; real definitions restored). Each planted bug made the tests fail:
  - Rederivation allowed to lean on other candidates (path-counting-like unsoundness): the cycle test, the revoke-paths test and the property test failed.
  - Ancestors ignoring inverse `tuple_to_userset`: 24 failures.
  - Revoke without rederivation: 20 failures.
- **Incident during the planted-bug check:** the third planted bug was broader than intended (`AND true OR …` precedence), so it deleted rows outside the candidate set in committed tests. It wiped the dev seed's 11 closure rows.
  - The real functions were restored and the closure rebuilt; `diff()` is empty again.
  - Every check after that ran on the restored state: the full suite (339), the 150-example property run, and consistency checks of dev and bench.

## 2026-11-04 — Phase 3 review fixes

The review used real two-connection experiments and a measurement on a random 14.6k-tuple graph, rolled back afterwards. It found two bugs and one hazard, all now fixed.

1. **Concurrent moves could leave two parents** (confirmed bug).
   - Two transactions moved the same document from f1 to f2 and from f1 to f3 at once, and the document ended with parents f2 *and* f3.
   - The second mover found f1 already revoked and never saw the first mover's new parent.
   - **Fix:** `move_object` locks the object's row in `public.objects` first, so moves of the same object run one at a time. After the lock is granted, the next statement's fresh READ COMMITTED snapshot sees the first mover's parent and revokes it.
2. **A legitimate revoke was rejected with a misleading error** (confirmed bug).
   - A READ COMMITTED transaction that *started before* a grant committed can see the grant. Revoking it at its own `now()` would invert the interval, so it was refused, but the error said "in the transaction that granted it".
   - **Fix:** `revoke_tuple` now distinguishes the two cases. `valid_from = now()` means the same transaction; `valid_from > now()` means this transaction started earlier, with the hint "retry in a new transaction".
   - Both raise SQLSTATE 55000. The adapter exception is renamed `SameTransactionRevoke` → **`RevokeTimeConflict`**.
   - I chose to refuse rather than adjust the timestamp, because a fudged `valid_to` would corrupt history.
3. **`020_api.sql` dropped `rebac_cte.check` on every re-apply** (hazard). The drop was unnecessary, and it would fail once anything depended on the function. **Fix:** removed.

### Regression tests
Both were confirmed to **fail against the old functions** before the fix was applied:
- `test_concurrent_moves_leave_exactly_one_parent`: waits until `pg_stat_activity` shows the second mover blocked on a lock, so it doesn't depend on timing.
- `test_revoke_by_transaction_started_before_grant`: also checks that a retry in a new transaction succeeds.

### Measured, not changed (input for Phase 6)
- **Graph:** random graph with 14,621 tuples, 2,000 users, 200 groups (150 random nesting edges, hence cycles), 500 folders and 5,000 documents.
- **Indexes:** they are used even after the plan cache switches to generic plans. `check` and `expand` use `rt_history_ix`; `lookup` uses `rt_active_reverse_ix`.
- **Duplication:** cyclic group nesting makes the (node, depth) deduplication produce a node once per depth level up to 32.
  - Forward searches: ×4.5–6.0 rows per distinct node.
  - One reverse search: ×11.0 (60,452 rows for 5,515 nodes).
- **Latency (mean):** check 32–44 ms, expand 85–134 ms, lookup 650–730 ms.
  - These are a single exploratory measurement, not benchmark results. They are not for the report.
- **Depth limit:** forward searches reached depth 32 on cycles, and correctly did **not** raise. Every node at the limit had already been seen at a shallower depth.
- **Why it isn't changed:** this cost comes from the approved UNION-dedupe design. Avoiding it would need a step-by-step search in PL/pgSQL that visits each node once, which is a different strategy and needs the user's decision.

### Test results
- `pytest`: **304 passed**, with 2 new regression tests.
- Dev and bench were verified clean afterwards: dev holds only the seed, and the live functions match the files on disk.

## 2026-11-04 — Phase 3: Strategy A (recursive CTE)

### Built
- **`sql/rebac_cte/010_traversal.sql`:** generic traversal driven by the namespace tables; no graph shape is hardcoded.
  - `_edges` (forward) and `_reverse_edges` (its exact inverse): one union branch per rewrite kind. Both are single SQL statements, so the planner inlines them into the recursive CTE; `EXPLAIN` confirms this on the seed.
  - `_reach` and `_reach_reverse`: recursive CTEs that return the minimum depth of every reachable node within the limit.
  - `max_depth()`: reads the session setting `rebac_cte.max_depth`, default 32.
- **`sql/rebac_cte/020_api.sql`:** the read API.
  - `check`, `check_at`, `lookup`, `lookup_at`, `expand`, `expand_at`, plus a diagnostic `min_depth`.
  - Depth-limit handling, and validation of undefined relations.
- **`sql/rebac_cte/030_mutations.sql`:** `grant_tuple`, `revoke_tuple`, `add_member`, `remove_member` and `move_object`. Each returns `(tuples_inserted, tuples_revoked)`.
- **`secureaccess/adapters/`:**
  - `base.py`: the `Authorizer` protocol, `MutationResult` (with closure counts reserved for Phase 4), and the SQLSTATE→Python error mapping.
  - `cte.py`: `CteAdapter`.
- **Migration runner:** now also applies *repeatable* scripts from `sql/rebac_cte/`, `sql/rebac_closure/` and `sql/rbac/`. A new `public.schema_repeatables` table records them, and a script is re-applied when its checksum changes.
- **Tests (44 new; 302 total):**
  - `test_cte_handbuilt.py`: every hand-built expectation, including depths. Plus full agreement with the oracle on every triple of every scenario, at every probe time, for check, expand and lookup, both current and historical.
  - `test_cte_depth_limit.py`: the limit semantics at L = 1..5 on all scenarios, at L = 1..3 on 60 random graphs, and the exact boundary.
  - `test_cte_mutations.py`: grant, revoke, re-grant, same-transaction revoke, add/remove member, move (two parents, partial, gap-free), and invalid inputs.
  - `test_cte_property.py`: model-based random mutation sequences, with one committed transaction per mutation. Checked after every mutation:
    - the database's active tuples equal the model
    - reported mutation counts equal the model's
    - `expand` on every node, plus sampled `check` and `lookup`, equal the oracle
  - At the end of each sequence, `check_at` and `expand_at` at every step's timestamp equal that step's snapshot.

### Approved deviation from Section 4
- **Cycle handling (4.4)** — approved by the user on 2026-11-04.
  - **What:** the recursive CTE uses `UNION` deduplication of `(node, depth)` rows, with the depth limit as a hard bound. Section 4.4 says "path tracking or the PostgreSQL CYCLE clause".
  - **Why:** per-path tracking grows exponentially on diamond-heavy graphs. With dedupe, cycles terminate and the work is polynomial: at most (L+1) × |reachable usersets| rows.

### Decisions not specified in CLAUDE.md
1. **Depth limit L** (default 32, set per session with `SET rebac_cte.max_depth = n`):
   - **Depth:** the number of tuple edges followed. `computed_userset` hops are free.
   - **ALLOW:** returned when the user is reachable at depth ≤ L. That answer is always correct.
   - **DENY or raise:** otherwise, the call returns FALSE only if the search was **not truncated**. If it was truncated (a node at depth exactly L has a cost-1 edge to something unseen), it raises SQLSTATE **54000** and the adapter raises `DepthLimitExceeded`. There is never a silent FALSE.
   - **expand and lookup:** they return either the exact answer or 54000, never a partial set.
   - **L < 1:** rejected with 22023.
   - **Conservative truncation:** a truncated DENY raises even if the cut-off part could not have reached the user.
2. **Undefined relations:** an undefined `type#relation` raises SQLSTATE 22023, and the adapter raises `ValueError`. This matches the oracle.
3. **Historical API beyond `check_at`:** I also exposed `lookup_at` and `expand_at`, plus a diagnostic `min_depth`.
4. **`lookup` searches in reverse**, outward from the user. `expand` and `check` search forward from the object.
5. **Mutation semantics:**
   - `grant_tuple` is idempotent: it returns (0,0) if the tuple is already active.
   - `revoke_tuple` returns (0,0) when there is nothing to revoke.
   - Revoking in the granting transaction raises SQLSTATE **55000** with an explanation, instead of letting the CHECK fail.
   - `move_object` revokes **every** active `parent` tuple except the new one, including odd ones such as a user as parent, then grants the new parent. Revocation and grant share one `now()`, so the handover is gap-free (old `valid_to` = new `valid_from`).
6. **Function names:** `grant_tuple`, `revoke_tuple`, `add_member`, `remove_member`, `move_object`. `check` is a reserved word, so it must always be schema-qualified (`rebac_cte.check`).
7. **Adapters** never commit or roll back; the caller owns the transaction mode. `MutationResult.closure_inserted` and `closure_deleted` are `None` for Strategy A.
8. **Repeatable strategy scripts** (plan item A5): strategy *functions* live in `sql/<strategy>/NNN_*.sql` and are re-applied when changed. Tables still go only in numbered migrations.
9. **Packaging:** `pyproject.toml` now uses package discovery (`secureaccess*`), so `secureaccess.adapters` is included.
10. **Test data:**
    - Tests load fixture graphs with fresh entities, mapped from fixture IDs, inside rolled-back transactions.
    - Committing tests (mutations and property) delete their own entities and tuples in teardown. This is the only place rows are ever deleted, and it's test cleanup, not a revocation path.
    - Random graphs are de-duplicated (`db_valid`) before loading, because the schema rightly rejects two identical active tuples.

### Known issues / limitations
- **Not performance-tuned yet:**
  - `EXPLAIN` on the seed confirms the edge functions are inlined and that the current-state predicate folds to `valid_to IS NULL`.
  - Index use on large graphs is unverified until Phase 6.
  - In particular, a generic plan for `lookup` may not be able to use the partial index `rt_active_reverse_ix`.
- **Cost of dedupe:** a node can be produced once per depth level, so cyclic graphs may cost up to (L+1)× the number of reachable nodes.
- **Transaction-time stamps:** timestamps are the transaction start time, not the commit time.
- **Unversioned namespace:** historical evaluation uses the current namespace.
- **For Phase 4:**
  - Strategies share `public.relationship_tuples`. If closure maintenance is trigger-based, Strategy A's write benchmarks would pay for it.
  - Benchmarks must therefore isolate strategies, for example by giving each strategy its own load in `secureaccess_bench`.

### Test results
- `pytest`: **302 passed** in 128 s.
- `test_cte_property.py` also passed at **150 examples** (`SECUREACCESS_PROPERTY_EXAMPLES=150`, 151 s).
- **Oracle agreement:** 100% on all hand-built scenarios (current and historical) and on all random mutation sequences.
- **Planted-bug check** (scratch only; the real definitions were restored and verified afterwards). Each planted bug made the tests fail:
  - inclusive `valid_to` in SQL: 4 failures
  - `tuple_to_userset` following userset tupleset tuples in SQL: 3 failures
  - adapter `move` that forgets to revoke old parents: caught by the property test
- **Failures fixed along the way:**
  - The random-graph depth test loaded duplicate active tuples, which the schema rejected. The fix was the test-side `db_valid` filter; Strategy A was unchanged.

## 2026-11-04 — Phase 2: oracle and hand-built fixtures

### Built
- `secureaccess/oracle.py`: pure-Python reference authorizer. It contains no SQL.
  - Data model: `RelationTuple`, `Rewrite` and `Namespace`.
  - `Oracle` methods: `check`, `check_at`, `expand`, `lookup` and `min_depth`.
  - Evaluation is a BFS over userset nodes `(type, id, relation)` with a visited set, so cycles terminate.
  - `min_depth` uses a 0-1 BFS (edges cost either 0 or 1).
- `secureaccess/oracle_loader.py`: the only bridge from the database to the oracle. It loads the namespace and every tuple version.
- `tests/fixtures/handbuilt.py`: the spec namespace transcribed by hand (`SPEC_NAMESPACE`) and 12 scenarios with hand-derived expectations: 117 checks, 35 expands and 25 lookups.
  - Scenarios: seed graph, nested groups, nested folders, group cycle (including a self-containing group), folder cycle, diamond (including a document with two parents), direct grants, editor-implies-viewer, revoke one of two paths, revoke the last path, historical checks and interval boundaries (with a re-grant and a move), and FK-valid tuples that grant nothing.
- `tests/reference_fixpoint.py`: an independent least-fixpoint evaluator (naive Kleene saturation), used only to cross-check the oracle.
- Tests:
  - `test_oracle_handbuilt.py`: every hand-built case, consistency between check, expand and lookup, and rejection of undefined relations.
  - `test_oracle_fixpoint.py`: Hypothesis, 300 random graphs × 7 time points, oracle compared with the fixpoint evaluator.
  - `test_oracle_seed_db.py`: the loaded namespace equals the spec, and the seed verdicts hold on the real dev database.

### Decisions not specified in CLAUDE.md
1. **Edge semantics for FK-valid but meaningless tuples.** These tuples are possible because A1 was not adopted. The fixed semantics, which every strategy must match:
   - A bare non-user subject in a `this` tuple contributes nothing. Examples: `folder:31#viewer@folder:30`, or `group:11#member@group:10` without `#member`.
   - `tuple_to_userset` only follows tupleset tuples whose `subject_relation IS NULL`. This matches OpenFGA, where a tupleset must name objects directly.
   - `tuple_to_userset` only follows a target whose type defines `ttu_relation`. For example, `document#parent@user:1` grants nothing.
2. **Current-state semantics:**
   - "Current" (`at = None`) means `valid_to IS NULL`; `valid_from` is ignored.
   - Historical semantics are `valid_from <= at < valid_to`, with an open end when `valid_to` is NULL.
3. **Depth definition:** the number of tuple edges followed. `this` and `tuple_to_userset` hops cost 1; `computed_userset` hops cost 0. I replaced the planned `max_depth_used` with `min_depth`, the shortest path. A depth-limited evaluator with limit L must ALLOW exactly when `min_depth <= L`, which gives Strategy A (Phase 3) a precise target. Depth expectations are hand-written for every ALLOW case that has one.
4. **`expand`** returns a flat set of user IDs, not a userset tree.
5. **`lookup`** is a brute-force `check` over every object of the type that appears in any tuple. Objects with no tuples can never be accessible, so this is complete.
6. **Undefined relations:** `check`, `expand` and `lookup` raise `ValueError` for a relation the type doesn't define, rather than returning false.
7. **Seed fixture IDs:** the seed scenario uses fixture IDs 1–9 (`SEED_IDS`). The DB test remaps them to the real IDs by name, so it doesn't depend on sequence values.
8. **Fixpoint cross-check:** a second, deliberately different evaluator checks the oracle. Hand-written expectations alone could share a blind spot with the oracle's author.

### Known issues / limitations
- **Union only:** no intersection or exclusion rewrites.
- **Unversioned namespace:** historical checks use the current rules.
- **Scale:** the oracle is unoptimized. It is fine for test graphs, not for XL graphs.
- **Shared author:** the fixpoint evaluator implements the same edge semantics (decision 1), so it validates the algorithm, not the semantic choices. The choices themselves are pinned by the hand-built scenario `fk_valid_but_meaningless`.

### Test results
- `pytest`: **258 passed**, with 59 from Phases 0–1.
  - 117 checks (with `check_at` and depth assertions), 35 expands, 25 lookups
  - 12 consistency tests, 2 meta tests
  - 2 fixpoint cross-checks: 300 Hypothesis examples, plus every hand-built scenario at 7 time points
  - 3 DB-backed seed tests
- **Seed verdicts on the real dev database:** Gaurav ALLOW, Rahul ALLOW, Priya DENY on Document 101.
- **Fixture correction during authoring:** one hand-written depth was wrong *before the first run*. In the diamond scenario, user3 viewing folder 31 has depth 4 (31→30→12→11→user3), not 5. I fixed it by re-deriving the path by hand.
- **Planted-bug check** (in memory only, not committed). The oracle tests catch every planted bug:
  - an inclusive `valid_to`: 9 failures
  - TTU following tupleset usersets: 4 failures
  - `computed_userset` dropped: 21 failures

## 2026-11-04 — Phase 1: core schema, namespace, seed

### Built
- `002_core_schema.sql`: the `entities` registry and the typed tables `users`, `groups` and `objects`, plus helper functions.
  - `entities` has one global identity sequence and `UNIQUE (entity_id)`.
  - Each typed table references `entities` through a composite FK and has a CHECK pinning its type column.
  - The helpers `create_user`, `create_group` and `create_object` allocate an ID and insert the typed row in one call.
- `003_namespace.sql`: `namespace_relations` and `namespace_rewrites`.
  - Rewrites cover `this`, `computed_userset` and `tuple_to_userset`.
  - A shape CHECK requires exactly the columns each kind needs.
  - FKs on the relation, computed and tupleset columns.
  - `UNIQUE NULLS NOT DISTINCT` on the full rule.
- `004_relationship_tuples.sql`: the tuple table, with every Section 4.1 constraint.
  - The partial unique index `rt_active_uq` uses `NULLS NOT DISTINCT WHERE valid_to IS NULL`.
  - Baseline indexes: `rt_active_reverse_ix` for reverse traversal and `rt_history_ix` for `check_at`.
- `005_namespace_config.sql`: the Section 4.2 configuration.
  - 9 relations and 15 rewrite rows.
  - An assertion that every `tuple_to_userset` target relation is defined.
- `secureaccess/seed.py` and `scripts/seed.py`: an idempotent seed of the prototype sample graph, dev only.
- `tests/test_constraints.py`: 49 tests covering constraints, the namespace configuration and the seed.

### Decisions not specified in CLAUDE.md
1. **Seed edges:** CLAUDE.md names the entities but not the edges.
   - Gaurav and Rahul are in engineering; Priya is in hr.
   - engineering can view Project Alpha; Gaurav also owns it.
   - hr can view Project Beta.
   - Document 101's parent is Alpha; Document 102's parent is Beta.
   - Expected on Document 101 (checked by the oracle in Phase 2): Gaurav ALLOW through 2 paths, Rahul ALLOW, Priya DENY.
2. **Proposed Section 4 additions A1 and A3 are NOT implemented** (rule 6: they were not approved).
   - A1 would add per-relation subject-type restrictions; A3 a tuple-immutability trigger.
   - Without them, the schema accepts tuples that satisfy the FKs but make no sense, such as a user as a document's `parent`.
   - "Revocation never deletes" is enforced only by the mutation API (Phase 3+), not by the database.
   - Either can be added later as a new migration if approved.
3. **ID column options:**
   - `entities.entity_id` is `GENERATED BY DEFAULT AS IDENTITY`, so the generator can `COPY` explicit IDs and then `setval()`.
   - `UNIQUE (entity_id)` guarantees "never reused across types" even for explicitly supplied IDs.
   - `tuple_id` and `rewrite_id` are `GENERATED ALWAYS`.
4. **FKs from `users`, `groups` and `objects` to `entities` are `ON DELETE RESTRICT`.** Section 4.1 specifies RESTRICT only for the tuple FKs. Deleting entities is not a supported operation.
5. **Each typed table has a `display_name TEXT NOT NULL` column.** It is for display only and is not unique; tuples never use names.
6. **Helper functions:** `create_user(name)`, `create_group(name)` and `create_object(type, name)`, all in `public`, prevent orphan entities. A test asserts that no orphans exist.
7. **Namespace constraints CLAUDE.md didn't ask for:**
   - Relation names must match `^[a-z][a-z0-9_]*$`.
   - A `computed_userset` may not reference its own relation.
   - `ttu_relation` has no FK, because the target type is only known from tuples. `005` asserts it is defined on some non-user type.
8. **Indexes:** besides `rt_active_uq` (which also serves forward lookups), I added `rt_active_reverse_ix` and `rt_history_ix` as baselines. Tuning per strategy is deferred to Phase 3+.
9. **Seed loading:** it inserts tuples directly with `ON CONFLICT … WHERE valid_to IS NULL DO NOTHING`, since the mutation API doesn't exist yet. It runs on dev only; bench has the schema and config but no data.
10. **Test isolation:** constraint tests run in a rolled-back transaction, with one savepoint per expected error, so seed data is never modified. A session fixture runs `migrate("dev")` and `seed()`, both idempotent, so the suite works on a clean database.

### Known issues / limitations
- **Transaction-time stamps:** `now()` is the transaction start time. Granting and then revoking the same tuple in **one transaction** violates `rt_validity_ck`; `test_revoke_in_same_transaction_as_grant_violates_check` documents this. The Phase 3 mutation API must handle it (proposal: raise a clear error). `valid_from` records transaction time, not commit time.
- **Union-only rewrites:** no intersection or exclusion.
- **Unversioned namespace:** historical checks will use the current rules.
- **Orphan entities:** an `entities` row without its typed row is possible through raw inserts. Prevented only by convention (the helpers) and detected by a test.
- **Superuser:** `PGUSER` is `postgres`, as noted in Phase 0.

### Test results
- `scripts/migrate.py --db all`, run twice: the first run applied 002–005 to both databases; the second applied 0.
- `scripts/seed.py`, run twice: same IDs both times (user 1–3, group 4–5, folder 6–7, document 8–9), and no duplicate tuples.
- Final state: dev has 9 entities, 8 tuples and 15 rewrites; bench has 0 entities, 0 tuples and 15 rewrites.
- `pytest`: **59 passed**, 10 from Phase 0 and 49 from Phase 1.
- One failure was fixed along the way. The entity-deletion test expected `ForeignKeyViolation`, but PostgreSQL raises `RestrictViolation` (SQLSTATE 23001) for `ON DELETE RESTRICT`.
  - The test now asserts the specific constraints `users_entity_fk`, `rt_subject_fk` and `rt_object_fk`.
  - The schema was unchanged by the fix.

## 2026-11-04 — Phase 0: tooling, databases, migration runner

### Built
- Repo setup: renamed the spec `claude.md.txt` to `CLAUDE.md` and the branch `master` to `main`. Added `.gitignore`, `requirements.txt` (pinned), `pyproject.toml` (package installed editable) and `.env.example`.
- Python environment: `.venv` on Python 3.14.7. Every pinned dependency installed from binary wheels.
- `secureaccess/db.py`: loads `.env`.
  - Hard allow-list: it only connects to `secureaccess_dev`, `secureaccess_bench` and `postgres`, and refuses the prototype `secureaccess` database (rule 4).
  - It never prints credentials.
- `secureaccess/migrations.py` and `scripts/migrate.py`: numbered migration runner.
  - Uses a `public.schema_migrations` tracking table.
  - Runs each migration in its own transaction.
  - Takes an advisory lock so two runs can't race.
  - Records a SHA-256 checksum per file, with line endings normalized to LF, and aborts if an applied migration has been edited. This enforces the append-only rule mechanically.
- `scripts/create_databases.py`: creates only the missing project databases and never drops anything.
- `scripts/check_connection.py`: connection check.
- `sql/migrations/001_schemas.sql`: creates the schemas `rebac_cte`, `rebac_closure` and `rbac`.

### Decisions
- `psql` is not on PATH. It was found at `C:\Program Files\PostgreSQL\18\bin\psql.exe` (18.6). The project doesn't depend on `psql`: every script uses psycopg.
- Migration numbering starts at `001_schemas.sql`. Section 7's `001_core_schema.sql` was only an example, so the core schema becomes `002`.
- Database tests **fail** rather than skip when `.env` is missing, so a gate cannot pass by silently skipping its checks.

### Known issues / notes
- The configured `PGUSER` is the `postgres` superuser. That's fine for this local PoC, but superuser bypasses privilege checks, so the tests do not exercise permission errors.
- The spec questions raised in the plan are still open before Phase 1:
  - seed edges
  - the `namespace_subject_types` and tuple-immutability triggers (additions to Section 4)
  - repeatable scripts for strategy functions
  - viewer-only `parent` inheritance

### Test results
- `scripts/check_connection.py`: dev and bench both OK, server 18.6.
- `scripts/migrate.py --db all`, run twice: the first run applied `001_schemas.sql` to both databases; the second applied 0.
- `pytest`: **10 passed**. These include:
  - the connection check
  - migrations applying twice
  - every migration file executing twice raw without error
  - an edited migration being rejected
  - the allow-list refusing `secureaccess`
  - checksums ignoring line endings
