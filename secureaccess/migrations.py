"""Migration runner: numbered append-only migrations + repeatable strategy scripts.

Purpose:
1. Apply `sql/migrations/NNN_<name>.sql` in version order, recording each in
   `public.schema_migrations` (tables, indexes, configuration data).
2. Then apply the *repeatable* scripts in `sql/core/` (shared functions), then
   `sql/rebac_cte/`, `sql/rebac_closure/` and `sql/rbac/` (strategy functions,
   all `CREATE OR REPLACE`), recording each
   in `public.schema_repeatables` and re-applying a script whenever its checksum
   changes - the Flyway "R__" model.

Guarantees:
- Each file runs in its own transaction; a failure rolls that file back.
- Running twice is a no-op.
- Numbered migrations are append-only: if an applied file's checksum no longer
  matches, the runner aborts instead of silently diverging (CLAUDE.md rule 5).
- A session advisory lock prevents two runners from racing on one database.

Known limitations:
- Checksums are computed over the file with line endings normalized to LF, so
  Git's CRLF conversion on Windows does not cause false mismatches.
- Down-migrations are not supported (by design: add a new migration instead).
- Repeatable scripts must only contain re-runnable DDL (CREATE OR REPLACE,
  DROP ... IF EXISTS of their own functions); tables belong in migrations.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import psycopg

from secureaccess.db import REPO_ROOT, Target, connect

MIGRATIONS_DIR = REPO_ROOT / "sql" / "migrations"
# Order matters: shared core functions first, then the strategies that call them.
REPEATABLE_DIRS: tuple[Path, ...] = tuple(REPO_ROOT / "sql" / d for d in ("core", "rebac_cte", "rebac_closure", "rbac"))
_FILENAME_RE = re.compile(r"^(\d{3})_[a-z0-9_]+\.sql$")
# Arbitrary constant key for pg_advisory_lock, unique to this project.
_LOCK_KEY = 0x5EC_ACCE55


@dataclass(frozen=True)
class Migration:
    version: int
    filename: str
    path: Path
    sql_text: str
    sha256: str


@dataclass(frozen=True)
class Repeatable:
    key: str          # e.g. "rebac_cte/010_functions.sql"
    path: Path
    sql_text: str
    sha256: str


class ChecksumMismatch(RuntimeError):
    """An already-applied migration file was edited (violates append-only rule)."""


def _read(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    return text, hashlib.sha256(text.encode("utf-8")).hexdigest()


def discover(directory: Path = MIGRATIONS_DIR) -> list[Migration]:
    """Return all migration files sorted by version; reject malformed names or duplicate versions."""
    migrations: list[Migration] = []
    seen: dict[int, str] = {}
    for path in sorted(directory.glob("*.sql")):
        match = _FILENAME_RE.match(path.name)
        if not match:
            raise ValueError(f"migration file name must look like 001_name.sql: {path.name}")
        version = int(match.group(1))
        if version in seen:
            raise ValueError(f"duplicate migration version {version}: {seen[version]}, {path.name}")
        seen[version] = path.name
        text, digest = _read(path)
        migrations.append(Migration(version, path.name, path, text, digest))
    return migrations


def discover_repeatables(directories: tuple[Path, ...] = REPEATABLE_DIRS) -> list[Repeatable]:
    """Repeatable scripts in directory order, then file name order."""
    found: list[Repeatable] = []
    for directory in directories:
        for path in sorted(directory.glob("*.sql")):
            if not _FILENAME_RE.match(path.name):
                raise ValueError(f"repeatable script name must look like 010_name.sql: {path}")
            text, digest = _read(path)
            found.append(Repeatable(f"{directory.name}/{path.name}", path, text, digest))
    return found


def _ensure_tracking_tables(conn: psycopg.Connection) -> None:
    # Bookkeeping tables, created by the runner itself.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS public.schema_migrations (
            version    INTEGER     NOT NULL CONSTRAINT schema_migrations_pk PRIMARY KEY,
            filename   TEXT        NOT NULL,
            sha256     TEXT        NOT NULL,
            applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS public.schema_repeatables (
            script     TEXT        NOT NULL CONSTRAINT schema_repeatables_pk PRIMARY KEY,
            sha256     TEXT        NOT NULL,
            applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )


def _apply_migrations(conn: psycopg.Connection, target: str, migrations: list[Migration]) -> list[str]:
    rows = conn.execute("SELECT version, sha256 FROM public.schema_migrations").fetchall()
    applied = {int(v): str(s) for v, s in rows}
    done: list[str] = []
    for m in migrations:
        if m.version in applied:
            if applied[m.version] != m.sha256:
                raise ChecksumMismatch(
                    f"{m.filename} was modified after being applied to {target}; "
                    "migrations are append-only - add a new migration instead"
                )
            continue
        with conn.transaction():
            # No parameters -> the whole file may contain multiple statements.
            conn.execute(m.sql_text.encode("utf-8"))
            conn.execute(
                "INSERT INTO public.schema_migrations (version, filename, sha256) VALUES (%s, %s, %s)",
                (m.version, m.filename, m.sha256),
            )
        done.append(m.filename)
    return done


def _apply_repeatables(conn: psycopg.Connection, scripts: list[Repeatable]) -> list[str]:
    rows = conn.execute("SELECT script, sha256 FROM public.schema_repeatables").fetchall()
    applied = {str(k): str(s) for k, s in rows}
    done: list[str] = []
    for r in scripts:
        if applied.get(r.key) == r.sha256:
            continue
        with conn.transaction():
            conn.execute(r.sql_text.encode("utf-8"))
            # Upsert the checksum of the version just applied.
            conn.execute(
                """
                INSERT INTO public.schema_repeatables (script, sha256) VALUES (%s, %s)
                ON CONFLICT (script) DO UPDATE SET sha256 = EXCLUDED.sha256, applied_at = now()
                """,
                (r.key, r.sha256),
            )
        done.append(r.key)
    return done


def migrate(
    target: Target,
    directory: Path = MIGRATIONS_DIR,
    repeatable_dirs: tuple[Path, ...] = REPEATABLE_DIRS,
) -> list[str]:
    """Apply pending migrations, then changed repeatable scripts. Returns what was applied."""
    migrations = discover(directory)
    scripts = discover_repeatables(repeatable_dirs)
    with connect(target, autocommit=True) as conn:
        conn.execute("SELECT pg_advisory_lock(%s)", (_LOCK_KEY,))
        try:
            _ensure_tracking_tables(conn)
            done = _apply_migrations(conn, target, migrations)
            done += _apply_repeatables(conn, scripts)
        finally:
            conn.execute("SELECT pg_advisory_unlock(%s)", (_LOCK_KEY,))
    return done
