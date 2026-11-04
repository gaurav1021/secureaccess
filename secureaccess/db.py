"""Database connection helpers.

Purpose: load connection settings from `.env` and open psycopg connections to
the two project databases (or the `postgres` maintenance database, used only
to create them).

Known limitations / safety:
- Hard guard: connections are only ever opened to `secureaccess_dev`,
  `secureaccess_bench`, or `postgres`. The user's prototype database
  `secureaccess` (CLAUDE.md rule 4) can never be reached through this module.
- Credentials are read from the environment and never logged or printed.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

import psycopg
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent

Target = Literal["dev", "bench", "maintenance"]

_DEFAULT_NAMES: dict[str, str] = {
    "dev": "secureaccess_dev",
    "bench": "secureaccess_bench",
    "maintenance": "postgres",
}
ALLOWED_DATABASES: frozenset[str] = frozenset(_DEFAULT_NAMES.values())

_env_loaded = False


def _load_env() -> None:
    """Load `.env` from the repo root once; real environment variables win."""
    global _env_loaded
    if not _env_loaded:
        load_dotenv(REPO_ROOT / ".env", override=False)
        _env_loaded = True


def database_name(target: Target) -> str:
    """Resolve a target to a database name, refusing anything outside the allow-list."""
    _load_env()
    if target == "dev":
        name = os.environ.get("PGDATABASE_DEV", _DEFAULT_NAMES["dev"])
    elif target == "bench":
        name = os.environ.get("PGDATABASE_BENCH", _DEFAULT_NAMES["bench"])
    elif target == "maintenance":
        name = _DEFAULT_NAMES["maintenance"]
    else:
        raise ValueError(f"unknown target {target!r}")
    if name not in ALLOWED_DATABASES:
        raise RuntimeError(
            f"refusing to connect to database {name!r}: only {sorted(ALLOWED_DATABASES)} are allowed"
        )
    return name


def connect(target: Target, *, autocommit: bool = False) -> psycopg.Connection:
    """Open a connection to the given project database.

    Host, port, user and password come from PGHOST/PGPORT/PGUSER/PGPASSWORD.
    """
    _load_env()
    missing = [v for v in ("PGUSER",) if not os.environ.get(v)]
    if missing:
        raise RuntimeError(f"missing settings in .env: {', '.join(missing)} (see .env.example)")
    return psycopg.connect(
        host=os.environ.get("PGHOST", "localhost"),
        port=int(os.environ.get("PGPORT", "5432")),
        user=os.environ["PGUSER"],
        password=os.environ.get("PGPASSWORD"),
        dbname=database_name(target),
        autocommit=autocommit,
        application_name="secureaccess",
    )
