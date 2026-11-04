# SecureAccess — Progress Log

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
