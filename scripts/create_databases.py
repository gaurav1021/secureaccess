"""Create the two project databases if they do not exist.

Creates `secureaccess_dev` and `secureaccess_bench` only. Never drops or
alters any database, and never touches the prototype `secureaccess` database.
Requires the configured PGUSER to have the CREATEDB privilege.

Usage (PowerShell, from the repo root):
    .\\.venv\\Scripts\\python.exe scripts\\create_databases.py
"""

from __future__ import annotations

import sys

from secureaccess.db import connect, database_name  # first: selects the psycopg driver

from psycopg import sql  # noqa: E402


def main() -> int:
    names = [database_name("dev"), database_name("bench")]
    # CREATE DATABASE cannot run inside a transaction block -> autocommit.
    with connect("maintenance", autocommit=True) as conn:
        for name in names:
            exists = conn.execute(
                "SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s", (name,)
            ).fetchone()
            if exists:
                print(f"{name}: already exists")
                continue
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
            print(f"{name}: created")
    return 0


if __name__ == "__main__":
    sys.exit(main())
