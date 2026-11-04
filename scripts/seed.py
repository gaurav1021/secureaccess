"""Load the prototype sample graph into secureaccess_dev (dev only; idempotent).

Usage (PowerShell, from the repo root):
    .\\.venv\\Scripts\\python.exe scripts\\seed.py
"""

from __future__ import annotations

import sys

from secureaccess.db import connect
from secureaccess.seed import seed


def main() -> int:
    with connect("dev") as conn:
        ids = seed(conn)
    for (entity_type, name), entity_id in ids.items():
        print(f"{entity_type}:{entity_id}  {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
