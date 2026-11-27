# SecureAccess — Project Instructions for Claude Code

## 1. Goal

Build and experimentally evaluate **SecureAccess: A Relationship-Based Authorization Engine in PostgreSQL**, a graduate database-systems research proof of concept.

Research question: *Can PostgreSQL efficiently implement fine-grained, relationship-based (Zanzibar-style) authorization, and how do different storage and evaluation strategies trade off authorization latency, write cost, storage, and consistency?*

Three strategies are compared behind one common interface:

- **A. Recursive CTE**: evaluate permissions at check time by traversing relationship tuples.
- **B. Materialized closure table**: precompute effective permissions; checks are indexed lookups.
- **C. RBAC baseline**: conventional users/roles/permissions, implemented fairly and indexed properly.

This is an experimental proof of concept. It is not a replacement for Zanzibar, OpenFGA, SpiceDB, Entra ID, or Okta, and nothing in code or report may claim otherwise.

## 2. Non-negotiable rules

1. **Correctness before performance.** No strategy is benchmarked until it agrees 100% with the Python oracle on the full test suite, including randomized tests.
2. **Never fabricate, estimate, or "fill in" results.** Every number in the report must trace to a file in `results/`. If an experiment fails, times out, or is infeasible, record that as the result.
3. **Do not handicap RBAC.** Give it the same indexing and tuning care as the other strategies.
4. **Do not touch the existing `secureaccess` database.** It holds the user's hand-built prototype. All work happens in two new databases created by scripts: `secureaccess_dev` (development and tests) and `secureaccess_bench` (benchmarks). Port the prototype's sample data (users Gaurav, Rahul, Priya; groups engineering, hr; Project Alpha, Project Beta, Document 101, Document 102) as seed data in `secureaccess_dev`.
5. **Migrations are numbered, idempotent, and append-only.** Never edit a migration after it has been applied; add a new one.
6. **Stop and ask the user before:** deviating from any decision in Section 4, dropping any database object outside the two project databases, installing system-level software, or changing PostgreSQL server configuration.
7. **Work phase by phase (Section 9).** At each gate, run the gate checks, update `PROGRESS.md`, commit, and stop with a short report. Do not start the next phase until the user says so.
8. **Be explicit about limitations.** If an implementation supports only a subset of Zanzibar semantics, say so in code comments, `PROGRESS.md`, and the report.

## 3. Environment

- OS: Windows; shell is PowerShell. Use Windows-compatible paths and commands.
- PostgreSQL 18, running locally. Verify `psql --version` first; if `psql` is not on PATH, ask the user for its location instead of guessing.
- Python 3.12+ in a project virtual environment (`.venv`).
- Libraries: `psycopg[binary]` (v3), `pytest`, `hypothesis`, `pandas`, `matplotlib`, `python-dotenv`. Add others only if clearly justified.
- Connection settings come from `.env` (PGHOST, PGPORT, PGUSER, PGPASSWORD). `.env` is gitignored; commit a `.env.example`. Never print or commit credentials.
- No cloud services or paid infrastructure.
- Git for version control; commit at the end of every phase.

## 4. Architecture decisions (settled — do not change without asking)

### 4.1 Identifiers and referential integrity

- All entity IDs are `BIGINT`. No name-based references (no `group:engineering`; use `group:<id>`).
- An `entities` registry gives polymorphic references real foreign keys:
  - `entities(entity_type TEXT, entity_id BIGINT, PRIMARY KEY (entity_type, entity_id))`, with `entity_type` restricted by CHECK to `user`, `group`, `folder`, `document`.
  - Use **one global identity sequence** for all entity IDs, so an ID is never reused across types.
  - `users`, `groups`, and `objects` each reference `entities` through a composite FK `(type, id)`; their type column is constrained by CHECK (`users` is always `user`, `objects` is `folder` or `document`).
- `relationship_tuples` columns: `tuple_id`, `object_type`, `object_id`, `relation`, `subject_type`, `subject_id`, `subject_relation` (nullable), `valid_from TIMESTAMPTZ NOT NULL DEFAULT now()`, `valid_to TIMESTAMPTZ NULL` (NULL means currently active).
  - FK `(object_type, object_id)` and FK `(subject_type, subject_id)` → `entities`, both `ON DELETE RESTRICT`.
  - FK `(object_type, relation)` → `namespace_relations`; FK `(subject_type, subject_relation)` → `namespace_relations` (MATCH SIMPLE, so NULL `subject_relation` is allowed).
  - `CHECK (valid_to IS NULL OR valid_to > valid_from)`.
  - At most one active copy of any tuple: a partial unique index on the six relationship columns `WHERE valid_to IS NULL`, using `NULLS NOT DISTINCT`.
- **Revocation never deletes.** It sets `valid_to = now()`. This preserves history for historical checks.

### 4.2 Namespace configuration (rules as data)

- `namespace_relations(object_type, relation)`: the valid relations per type.
- `namespace_rewrites`: union-only Zanzibar userset rewrites per `(object_type, relation)`:
  - `this`: direct tuples, including usersets such as `group:<id>#member`.
  - `computed_userset`: another relation on the same object (e.g. `editor` implies `viewer`).
  - `tuple_to_userset`: follow a tupleset relation to other objects, then use a relation there (e.g. `parent` → folder's `viewer`).
- Initial configuration:
  - `group#member`: this (nested groups via `group:<id>#member` subjects).
  - `folder#owner`: this. `folder#editor`: this, computed owner. `folder#viewer`: this, computed editor, tuple_to_userset(parent → viewer). `folder#parent`: this (supports nested folders).
  - `document#owner`, `document#editor`, `document#viewer`, `document#parent`: same pattern as folder.
- Intersection and exclusion rewrites are out of scope. State this as a limitation.

### 4.3 Common interface (all three strategies)

SQL functions per strategy, in separate schemas `rebac_cte`, `rebac_closure`, `rbac`:

- `check(user_id, permission, object_type, object_id) → boolean`
- `lookup(user_id, permission, object_type) → set of object_id`
- `expand(permission, object_type, object_id) → set of user_id`
- Mutations: grant/revoke tuple, add/remove group member, move object to a new parent.

A Python adapter class per strategy exposes the same methods, so tests and benchmarks are strategy-agnostic.

### 4.4 Strategy A — Recursive CTE

- Generic, driven by the namespace tables. No graph shape hardcoded in SQL.
- Must handle cycles (path tracking or the PostgreSQL `CYCLE` clause) and enforce a configurable max depth (default 32). Document exactly what happens when the depth is exceeded.
- Supports **historical checks**: `check_at(..., at TIMESTAMPTZ)` evaluates only tuples whose `[valid_from, valid_to)` contains `at`.
- Watch recursive-CTE type consistency (e.g. arrays of `VARCHAR(n)` vs `VARCHAR`); cast explicitly.

### 4.5 Strategy B — Closure table

- `rebac_closure.closure(user_id, permission, object_type, object_id)` with a primary key, plus indexes supporting `check`, `lookup`, and `expand`. Intermediate closures (e.g. transitive group membership) are allowed if justified.
- Represents **current state only**. Historical checks are served by Strategy A; document this.
- Maintenance runs **in the same transaction** as the tuple change (trigger or explicit procedure; choose one, justify it, and use it consistently).
  - Grants: incremental insertion of newly derived rows.
  - Revocations: **delete-and-rederive** scoped to affected (user, object) pairs. Path counting alone is forbidden because it is unsound on cyclic group graphs.
- Provide `rebac_closure.rebuild()` (full recomputation). Tests must assert that incremental state equals a full rebuild.
- Every mutation reports rows inserted and deleted in the closure (for write-amplification measurement).

### 4.6 Strategy C — RBAC baseline

- RBAC0: `roles`, `permissions(action, object_type, object_id)`, `user_roles`, `role_permissions`, all properly indexed.
- Mapping from the ReBAC graph: one role per group. Nested groups are flattened into `user_roles`; folder inheritance is expanded into `role_permissions`.
- Mutations operate on the RBAC tables directly, with their real cost measured (e.g. adding a document to a shared folder requires inserting `role_permissions` for every role with access to that folder).
- Record the number of roles and assignments needed for each graph as the expressiveness metric.

## 5. Python components

- `generator.py`: seeded, parameterized synthetic graphs. Parameters include users, groups, group nesting depth, folders, folder depth, documents, fan-out, cycle rate, and multi-path rate. Shapes: shallow-wide, deep-narrow, cyclic, diamond-heavy. Scales by tuple count: S ≈ 10³, M ≈ 10⁴, L ≈ 10⁵, XL ≈ 10⁶. Bulk-load with `COPY`.
- `oracle.py`: pure-Python BFS authorizer, written independently of the SQL. It reads the namespace configuration and tuples as data, and supports current and historical checks.
- `tests/`:
  - Hand-built cases: Gaurav/Rahul/Priya seed graph (Gaurav ALLOW, Rahul ALLOW, Priya DENY on Document 101), nested groups, nested folders, a cycle, a diamond, direct user grants, editor-implies-viewer, revoking one of two paths (access must remain), revoking the last path (access must disappear), historical checks before and after revocation.
  - Constraint tests: inserts with dangling references, invalid relations, and duplicate active tuples must fail.
  - Property-based tests (`hypothesis`): random graphs plus random mutation sequences; after every mutation, all strategies agree with the oracle for sampled (user, permission, object) triples, and closure equals a full rebuild.
- `benchmark.py`: harness following Section 6. Writes raw per-operation CSVs to `results/raw/`.
- `analysis.py`: produces figures (PNG) and summary tables (Markdown) in `results/figures/` and `results/tables/` from raw CSVs only.

## 6. Benchmark methodology

- Record environment in `results/env.json`: CPU, RAM, OS, PostgreSQL version, `shared_buffers`, `work_mem`, `effective_cache_size`.
- Run `VACUUM ANALYZE` after every load.
- Fixed random seeds. Warm-up of at least 500 operations before measuring.
- At least 5,000 checks per (strategy, scale, shape) configuration. Reduce for XL only if necessary, and document it.
- Check workload: roughly 50% allow and 50% deny, sampled across path depths.
- Client-side timing with `time.perf_counter_ns()`, single connection, prepared statements. Capture `EXPLAIN (ANALYZE, BUFFERS)` plans for representative queries into `results/plans/`.
- Three repetitions per configuration. Report p50, p95, p99, and the spread across repetitions.
- Writes: grant, revoke, add/remove member, move document. Record latency and rows touched.
- Storage: `pg_total_relation_size` per table, split into heap and indexes.
- Crossover: mixed workloads at read:write ratios from 1000:1 to 1:1; report where strategy rankings change.
- Consistency: two concurrent connections; a revocation commits while checks run, under READ COMMITTED and REPEATABLE READ. Report observed behavior for each strategy.
- `statement_timeout` per operation (e.g. 30 s). Timeouts are recorded as results, not discarded.

## 7. Repository layout

```
secureaccess/
├── CLAUDE.md
├── PROGRESS.md
├── README.md
├── .env.example
├── requirements.txt
├── sql/
│   ├── migrations/        -- 001_core_schema.sql, 002_namespace.sql, ...
│   ├── rebac_cte/
│   ├── rebac_closure/
│   └── rbac/
├── secureaccess/          -- Python package: db.py, adapters/, generator.py, oracle.py, benchmark.py, analysis.py
├── scripts/               -- create_databases, migrate, seed, run_benchmarks (PowerShell-friendly)
├── tests/
├── results/               -- env.json, raw/, plans/, figures/, tables/
└── report/
    └── report.md
```

## 8. Code standards

- SQL: comments on every non-trivial query, explicit casts, no `SELECT *` in library code.
- Python: type hints, small functions, parameterized queries only (no string-built SQL with user values).
- Each module has a top comment stating its purpose and known limitations.

## 9. Phases and gates

| Phase | Work | Gate |
|---|---|---|
| 0 | Repo, venv, `.env`, create `secureaccess_dev` and `secureaccess_bench`, migration runner | Connection check passes; migrations apply twice without error |
| 1 | Core schema, entities registry, namespace tables and config, seed data | Constraint tests pass |
| 2 | Oracle and hand-built test fixtures | Oracle passes all hand-built cases |
| 3 | Strategy A (CTE), including `check_at`, `lookup`, `expand` | 100% oracle agreement: hand-built and property-based |
| 4 | Strategy B (closure) with incremental maintenance and `rebuild()` | 100% agreement after random mutation sequences, including cycles; incremental equals rebuild |
| 5 | Strategy C (RBAC) and graph-to-RBAC mapping | 100% agreement on current-state checks |
| 6 | Generator and benchmark harness | Smoke benchmark at scale S completes for all strategies |
| 7 | Full benchmark runs | All configurations produce CSVs or recorded failures |
| 8 | Analysis, figures, report draft, README | Definition of done (Section 10) satisfied |

At each gate: run the checks, append a dated entry to `PROGRESS.md` (what was built, decisions made, known issues, test results), commit as `phase N: <summary>`, and stop for review.

## 10. Definition of done

- A clean clone plus README steps reproduces every figure on Windows with PostgreSQL 18.
- All tests pass, including property-based tests at their configured example counts.
- `results/` contains raw data, plans, environment info, figures, and tables.
- `report/report.md` covers: introduction, background (RBAC, Zanzibar, OpenFGA/SpiceDB), design, the three strategies, methodology, results, discussion of the crossover point, limitations, and conclusion.
- The report separates **hypotheses** from **measured findings**, cites the result file for every number, and makes no performance claims about OpenFGA or SpiceDB (they are discussed architecturally only, since they are not measured).
- Limitations stated: single node, synthetic data, union-only rewrites, no zookie-style distributed consistency, no caching layer, closure table current-state only.
## 11. Approved decisions from review

Settled after review. Do not change without asking. PROGRESS.md has the background for each.

### 11.1 Benchmark environment (user decisions, 2026-11-17 and 2026-11-24)

- **psycopg driver.** Use the pure-Python implementation (`PSYCOPG_IMPL=python`) with PostgreSQL's own `libpq.dll`, selected in `secureaccess/driver.py`. Windows Smart App Control blocks `psycopg[binary]`'s compiled module. Results record the driver; the report states that latencies include its overhead.
- **Server tuning (`ALTER SYSTEM`).** Based on 32 GB of RAM:
  - `shared_buffers = 8GB` (25 %)
  - `effective_cache_size = 22938MB` (70 %)
  - `work_mem = 64MB`
  - `random_page_cost = 1.1`

  `env.json` records every setting with its source. The harness refuses to start while a setting waits for a restart.

### 11.2 Phase 6: generator, workloads, harness

1. **Generator** (`generator.py`):
   - **Composition**, as fractions of the target tuple count T: users 0.15·T, each in 2 groups; groups = users / 10; folder parents ~0.05·T; document parents ~0.35·T; folder grants to groups ~0.05·T; folder grants to users ~0.05·T; document grants to users ~0.15·T. Grants are viewer / editor / owner = 70 / 20 / 10 %.
   - **Shapes:**

     | Shape | Group depth | Folder depth | Fanout | Cycle rate | Multi-path rate |
     |---|---|---|---|---|---|
     | shallow_wide | 2 | 2 | 50 | 0 | 0.05 |
     | deep_narrow | 8 | 16 | 1 | 0 | 0 |
     | cyclic | 4 | 4 | 5 | 0.25 | 0.05 |
     | diamond_heavy | 4 | 4 | 5 | 0 | 0.5 |

   - **Cycles** are generated only in group nesting, never in folders.
   - **Loaded tuples** are valid from 2000-01-01.
   - **Loading:** only `secureaccess_bench` is ever loaded; `reset_bench` refuses any other database.
2. **Check workload:**
   - 50 % allow and 50 % deny.
   - Allows are spread round-robin over the realized path depths, using the oracle's `expand_with_depth`.
   - Denies use the same sampled objects.
   - Targets are 70 % documents and 30 % folders, with viewer / editor / owner = 60 / 25 / 15 %.
   - `group#member` checks are not in the workload.
3. **Write pairs.** Every write is a "do" followed by an "undo" through the same strategy, so all derived stores stay valid between strategies without reloading. An undo that fails is retried once without a timeout; a second failure aborts the configuration.
   - Seven write types: grant/revoke user→document, grant/revoke group→folder, add/remove member, move a single-parent document.
4. **Lookups and expands** (500 each) are benchmarked too. Their results are recorded as sizes.
5. **Reads are interleaved.** There is one warmed-up connection per strategy, and the workloads run in blocks of 250 operations that cycle through the strategies (order rotated per block). This keeps machine drift from favouring one strategy.
6. **Mixed workloads:** 2,002 operations per ratio (1000:1, 100:1, 10:1, 1:1) and strategy. Write slots alternate the do and the undo of a pair.
7. **Consistency experiment.** A probe user's only path is a direct grant. A reader checks it in a loop inside one transaction (READ COMMITTED or REPEATABLE READ), and a writer revokes it after ⅓ of the run. Every check is recorded.
8. **Plans** are captured with session-level `auto_explain`, after all timed phases of a configuration. Timed sessions assert that `auto_explain` is off.
9. **Connections:**
   - autocommit, so each operation is one transaction
   - `prepare_threshold = 0`
   - `statement_timeout` 30 s per operation
   - timeouts, depth-limit errors and errors are recorded as statuses
10. **Environment guard.** The harness refuses to run on battery power without `--allow-battery`. Before and after every configuration it records the power source, power plan, CPU load and free commit memory.
11. **Output:** per-operation files are gzip-compressed CSV (`.csv.gz`); summary files are plain CSV.
12. **Strategy C maintenance**, matching Strategy B's for fairness:
    - Grants insert incrementally.
    - Revocations examine only the candidate assignments: (groups reaching N) × users(M), and (object nodes reaching N with no group in between) × roles(M). Candidates are read from the stored state before the revoke and re-checked on the new graph.

### 11.3 Phase 7: full benchmark run (user decisions, 2026-11-27)

| | S | M | L | XL |
|---|---|---|---|---|
| Checks × repetitions | 5,000 × 3 | 5,000 × 3 | 5,000 × 3 | 1,000 × 3 |
| Lookups / expands | 500 / 500 | 500 / 500 | 100 / 100 | 50 / 25 |
| Write pairs per type | 100 | 100 | 100 | 25 |
| Mixed operations per ratio | 2,002 | 2,002 | 2,002 | 1,002 |
| Time cap per configuration | 1 h | 4 h | 10 h | 8 h |
| Build time cap per strategy | 30 min | 1 h | 2.5 h | 2.5 h |
| Disk cap | 10 GB | 20 GB | 40 GB | 60 GB |

1. **Reduced build caps.** A build that planning probes projected far above its cap gets a 30-minute attempt: the closure at L cyclic, XL deep_narrow, XL diamond_heavy and XL cyclic, and RBAC at XL cyclic. The attempt is recorded as infeasible with the measured rows built, build rate and elapsed time. A projection is never recorded as a result.
2. **Caps.** A run that exceeds a cap is recorded as infeasible. Timeouts (30 s per operation; the rest of an operation type is skipped after 20) and infeasible results are results, not reasons to stop.
3. **Verification.** The full derived-state verification (`diff()`) runs only when the build took 30 minutes or less. Results and the report must say wherever it was skipped. Every benchmarked check, in the reads and mixed phases, is compared with its oracle label at every scale.
4. **Run control.** Run S, M, L and XL in order, with `--resume` after a crash, and commit after each scale. Stop only for errors, oracle mismatches, or a crash that `--resume` can't recover from.
