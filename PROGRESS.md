# SecureAccess — Progress Log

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
