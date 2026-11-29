# SecureAccess

A relationship-based (Zanzibar-style) authorization engine in PostgreSQL. This is a graduate database-systems research proof of concept, not a replacement for Zanzibar, OpenFGA, SpiceDB, Entra ID or Okta.

The report is `report/report.md`, generated from the committed benchmark results in `results/`. `PROGRESS.md` is the development log.

## Regenerating the tables, figures and report (no database needed)

Everything in the report can be regenerated from the committed raw results without PostgreSQL and without running any benchmark. On Windows with PowerShell:

1. Create the virtual environment and install the package (any Python from 3.12 up):

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m pip install -e .
   ```

2. Regenerate the tables and figures from `results/raw`, `results/env.json`, `results/logs` and `results/power_events.csv`:

   ```powershell
   .\.venv\Scripts\python.exe -m secureaccess.analysis results
   .\.venv\Scripts\python.exe scripts\make_report_figures.py --results results
   ```

   The first command writes `results/tables/*.md` and `results/figures/*.png`; the second writes `report/figures/` (three report figures and the values plotted in figure 3).

3. Rebuild the report and check every number in it:

   ```powershell
   .\.venv\Scripts\python.exe scripts\build_report.py --results results
   .\.venv\Scripts\python.exe scripts\check_report_numbers.py
   ```

   `build_report.py` fills `report/report_template.md` with numbers copied from the generated tables and writes `report/report.md`; numbers measured while the machine ran on battery are marked with a dagger. `check_report_numbers.py` regenerates every table from `results/raw` into a temporary directory and requires it to be identical to `results/tables/`, then checks that every number in the report appears in the source it cites. It exits with 0 when everything matches.

4. Check that nothing changed: `git status` should list no modified files under `results/`, `report/figures/` or `report/report.md`.

To build the report from another results directory (for example a new benchmark run written with `--out results2`), pass `--results results2` to the three scripts and to `secureaccess.analysis`.

## Setting up the database (for tests and benchmarks)

Windows, PowerShell, PostgreSQL 18.

1. Create the virtual environment and install the package (as above):

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m pip install -e .
   ```

   Any Python version from 3.12 up works.

2. Copy `.env.example` to `.env` and fill in `PGUSER` and `PGPASSWORD`. The file must be named exactly `.env`, not `.env.txt`.

   **psycopg driver:** the project uses psycopg's pure-Python implementation by default, with the PostgreSQL installation's own `libpq.dll` (`PG_BIN_DIR`, default `C:\Program Files\PostgreSQL\18\bin`).
   - Why: on the development machine, Windows Smart App Control blocks the compiled module that `psycopg[binary]` ships.
   - The selection happens when the `secureaccess` package is imported (`secureaccess/driver.py`). Code that imports psycopg itself must import `secureaccess` first.
   - To use the compiled driver where it isn't blocked, set `PSYCOPG_IMPL=binary` in `.env`.
   - Benchmark results record which implementation was used, because the pure-Python driver adds client-side overhead to every query.

3. Create the databases, check the connection and apply the migrations:

   ```powershell
   .\.venv\Scripts\python.exe scripts\create_databases.py
   .\.venv\Scripts\python.exe scripts\check_connection.py
   .\.venv\Scripts\python.exe scripts\migrate.py --db all
   .\.venv\Scripts\python.exe scripts\seed.py
   ```

   `seed.py` loads the sample graph into `secureaccess_dev` only, and is safe to run more than once.

   `migrate.py` applies the numbered migrations in `sql/migrations/`. It then re-applies any strategy script in `sql/rebac_cte/`, `sql/rebac_closure/` or `sql/rbac/` whose content has changed.

4. Run the tests:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest
   ```

   The property-based database tests commit real transactions and clean up after themselves. Their example count is set by `SECUREACCESS_PROPERTY_EXAMPLES` (default 40):

   ```powershell
   $env:SECUREACCESS_PROPERTY_EXAMPLES = 200; .\.venv\Scripts\python.exe -m pytest tests\test_cte_property.py
   ```

## Using Strategy A (recursive CTE)

```sql
SELECT rebac_cte.check(1, 'viewer', 'document', 8);         -- current state
SELECT rebac_cte.check_at(1, 'viewer', 'document', 8, now() - interval '1 day');
SELECT * FROM rebac_cte.lookup(1, 'viewer', 'document');
SELECT * FROM rebac_cte.expand('viewer', 'document', 8);
SET rebac_cte.max_depth = 10;                                 -- default 32
```

If the search would need to go deeper than `rebac_cte.max_depth`, the call raises SQLSTATE 54000 instead of answering. A check never returns a silent FALSE because of the depth limit.

## Using Strategy B (closure table)

```sql
SELECT rebac_closure.check(1, 'viewer', 'document', 8);       -- primary-key probe
SELECT * FROM rebac_closure.lookup(1, 'viewer', 'document');
SELECT * FROM rebac_closure.expand('viewer', 'document', 8);
SELECT * FROM rebac_closure.grant_tuple('document', 8, 'viewer', 'user', 3);
-- returns (tuples_inserted, tuples_revoked, closure_inserted, closure_deleted)
SELECT * FROM rebac_closure.rebuild();   -- full recomputation, e.g. after a bulk load; returns (deleted, inserted)
SELECT * FROM rebac_closure.diff();      -- empty when the closure matches a rebuild
```

`rebuild()` and `diff()` work in batches of users (optional argument, default 100). `rebuild()` applies only the difference, so readers keep a consistent snapshot while it runs. Run `ANALYZE rebac_closure.closure` after a large rebuild or load.

The closure reflects only writes made through the `rebac_closure` mutation functions. After raw or bulk writes to `public.relationship_tuples`, or writes through Strategy A, run `rebac_closure.rebuild()`. Closure writes need READ COMMITTED isolation and are serialized by one advisory lock. The closure holds current state only; for historical checks use `rebac_cte.check_at`.

## Using Strategy C (RBAC baseline)

```sql
SELECT rbac.check(1, 'viewer', 'document', 8);       -- permission -> roles -> (user, role) probe
SELECT * FROM rbac.lookup(1, 'viewer', 'document');
SELECT * FROM rbac.expand('viewer', 'document', 8);
SELECT * FROM rbac.grant_tuple('document', 8, 'viewer', 'user', 3);
-- returns (tuples_inserted, tuples_revoked, rbac_inserted, rbac_deleted): user_roles + role_permissions rows
SELECT * FROM rbac.rebuild();   -- full mapping, e.g. after a bulk load; returns (deleted, inserted)
SELECT * FROM rbac.diff();      -- empty when the RBAC tables match the full mapping
SELECT * FROM rbac.stats();     -- roles and assignments (expressiveness metric); canonical right after rebuild()
```

The relationship graph is mapped to RBAC0 (`rbac.roles`, `rbac.permissions`, `rbac.user_roles`, `rbac.role_permissions`):

- **Roles:** one role per group, plus a singleton role for each user who holds a direct grant.
- **`user_roles`:** nested groups are flattened, so a user is assigned to every group role whose membership includes them, directly or transitively.
- **`role_permissions`:** folder inheritance and editor/owner implications are expanded.

The mapping is exact for the configured namespace, cycles included. The argument is in `sql/rbac/010_graph.sql`.

As with Strategy B:

- The RBAC tables reflect only writes made through the `rbac` mutation functions; run `rbac.rebuild()` after other writes.
- Writes need READ COMMITTED isolation and are serialized by one advisory lock.
- Only the current state is held.

## Running the benchmarks

The harness runs only against `secureaccess_bench`, and every configuration **reloads** it. Each (scale, shape) configuration:

1. generates a seeded graph and bulk-loads it with COPY
2. builds Strategy B's closure and Strategy C's RBAC tables, then runs `VACUUM ANALYZE`
3. runs the read, plan, write, mixed and consistency phases
4. verifies that B and C still equal a full recomputation

```powershell
.\.venv\Scripts\python.exe scripts\run_benchmarks.py --profile full --scales S M --out results
.\.venv\Scripts\python.exe scripts\run_benchmarks.py --help
```

- **Profiles:**
  - `full` follows the methodology: 5,000 checks with 500 warm-up operations, 3 repetitions, 500 lookups and 500 expands, 100 write pairs per write type, mixed ratios 1000:1 to 1:1, and a 30 s statement timeout per operation. L and XL use fewer lookups and expands, and XL fewer checks, write pairs and mixed operations, plus their own caps; `results/tables/profile.md` lists the effective values per scale.
  - `smoke` runs the same phases with small counts, for testing the harness.
- **Shapes:** `shallow_wide`, `deep_narrow`, `cyclic`, `diamond_heavy`.
- **Scales:** S, M, L, XL, at about 10³, 10⁴, 10⁵ and 10⁶ tuples.
- **Output, under `--out`:**
  - `env.json`: machine, PostgreSQL settings, psycopg driver, git commit, profile, power state.
  - `raw/<scale>_<shape>/`: `load.csv`, `storage.csv`, `expressiveness.csv` and `verify.csv`, plus the gzip-compressed per-operation files `workload_checks`, `reads`, `writes`, `mixed` and `consistency` (`.csv.gz`).
  - `plans/<scale>_<shape>/`: `EXPLAIN (ANALYZE, BUFFERS)` output for representative operations, captured with session-level `auto_explain`.
- **Caps and resume:**
  - A profile can set, per configuration, a time cap, a build time cap and a disk cap, plus per-scale overrides of the operation counts.
  - Work that exceeds a cap is recorded in `raw/<scale>_<shape>/infeasible.csv`:
    - A build over its cap marks only that strategy as infeasible, and the other strategies continue.
    - Any later cap ends the configuration.
  - After 20 statement timeouts of one (phase, strategy, operation), that strategy's remaining operations of that kind are recorded as `skipped_after_timeouts`.
  - `progress.json` lists finished configurations. After a crash, re-run the same command with `--resume`; a configuration that did not finish is re-run from scratch.
- **Analysis:** `.\.venv\Scripts\python.exe -m secureaccess.analysis <output-dir>` writes Markdown tables to `<output-dir>\tables\` and PNG figures to `<output-dir>\figures\`, from the raw CSVs only.
- **Environment for meaningful timings:**
  - The harness refuses to start on battery power (`--allow-battery` overrides this and is recorded), and while a PostgreSQL setting waits for a restart.
  - It records the power source only before and after each configuration; it does not watch it during one. In the committed run the laptop switched to battery several times; `results/power_events.csv` holds the Windows power events, and the report marks every affected number. Export the events after a run with `Get-WinEvent -FilterHashtable @{LogName='System'; Id=105}` and keep the harness's console output in `results/logs/run_<scale>.log` (the report's power overlay needs both).
  - Keep the machine awake and close other heavy applications.
  - On hybrid CPUs (performance and efficiency cores) the Windows power mode affects latency. The active power plan and the CPU load are recorded before and after every configuration.
