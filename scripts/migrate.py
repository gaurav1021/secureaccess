"""Apply pending numbered migrations.

Usage (PowerShell, from the repo root):
    .\\.venv\\Scripts\\python.exe scripts\\migrate.py --db all
"""

from __future__ import annotations

import argparse
import sys

from secureaccess.migrations import migrate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", choices=["dev", "bench", "all"], default="all")
    args = parser.parse_args()
    targets = ["dev", "bench"] if args.db == "all" else [args.db]
    for target in targets:
        applied = migrate(target)  # type: ignore[arg-type]
        if applied:
            print(f"{target}: applied {len(applied)} migration(s): {', '.join(applied)}")
        else:
            print(f"{target}: up to date (0 migrations applied)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
