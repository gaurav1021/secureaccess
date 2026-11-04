"""Connection check: prints server version, database and user for each project database.

Never prints credentials.

Usage (PowerShell, from the repo root):
    .\\.venv\\Scripts\\python.exe scripts\\check_connection.py
"""

from __future__ import annotations

import sys

from secureaccess.db import connect


def main() -> int:
    for target in ("dev", "bench"):
        with connect(target) as conn:  # type: ignore[arg-type]
            row = conn.execute(
                "SELECT current_setting('server_version'), current_database(), current_user"
            ).fetchone()
            assert row is not None
            version, db, user = row
            print(f"{target}: OK  server={version}  database={db}  user={user}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
