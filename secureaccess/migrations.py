"""Numbered, append-only migration runner.

Purpose: apply `sql/migrations/NNN_<name>.sql` files in version order to a
project database, recording each in `public.schema_migrations`.

Guarantees:
- Each migration runs in its own transaction; a failure rolls that file back.
- Already-applied versions are skipped, so running twice is a no-op.
- Append-only is enforced: if an applied file's checksum no longer matches,
  the runner aborts instead of silently diverging (CLAUDE.md rule 5).
- A session advisory lock prevents two runners from racing on one database.

Known limitations:
- Checksums are computed over the file with line endings normalized to LF, so
  Git's CRLF conversion on Windows does not cause false mismatches.
- Down-migrations are not supported (by design: add a new migration instead).
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import psycopg

from secureaccess.db import REPO_ROOT, Target, connect

MIGRATIONS_DIR = REPO_ROOT / "sql" / "migrations"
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


class ChecksumMismatch(RuntimeError):
    """An already-applied migration file was edited (violates append-only rule)."""


def _normalized(text: str) -> str:
    return text.replace("\r\n", "\n")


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
        text = _normalized(path.read_text(encoding="utf-8"))
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        migrations.append(Migration(version, path.name, path, text, digest))
    return migrations


def _ensure_tracking_table(conn: psycopg.Connection) -> None:
    # Bookkeeping table for applied migrations; created by the runner itself.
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


def _applied(conn: psycopg.Connection) -> dict[int, tuple[str, str]]:
    rows = conn.execute(
        "SELECT version, filename, sha256 FROM public.schema_migrations ORDER BY version"
    ).fetchall()
    return {int(v): (str(f), str(s)) for v, f, s in rows}


def migrate(target: Target, directory: Path = MIGRATIONS_DIR) -> list[str]:
    """Apply pending migrations to `target`. Returns the filenames applied (empty if up to date)."""
    migrations = discover(directory)
    applied_now: list[str] = []
    with connect(target, autocommit=True) as conn:
        conn.execute("SELECT pg_advisory_lock(%s)", (_LOCK_KEY,))
        try:
            _ensure_tracking_table(conn)
            applied = _applied(conn)
            for m in migrations:
                if m.version in applied:
                    _, recorded_sha = applied[m.version]
                    if recorded_sha != m.sha256:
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
                applied_now.append(m.filename)
        finally:
            conn.execute("SELECT pg_advisory_unlock(%s)", (_LOCK_KEY,))
    return applied_now
