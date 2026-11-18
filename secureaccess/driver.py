"""psycopg driver selection (runs when the `secureaccess` package is imported).

Purpose: make every script, test and benchmark use one known psycopg
implementation, chosen before psycopg is first imported (psycopg fixes its
implementation at import time).

Default: the pure-Python implementation (PSYCOPG_IMPL=python) with the libpq
of the local PostgreSQL installation (PG_BIN_DIR, default
C:\\Program Files\\PostgreSQL\\18\\bin, prepended to this process's PATH only).
Reason: since 2026-11-17, Windows Smart App Control blocks the compiled module
of psycopg[binary] on the development machine; the user chose the pure-Python
driver over changing that security setting. Both settings can be overridden in
`.env` or the environment (e.g. PSYCOPG_IMPL=binary once the block is lifted).

Known limitations:
- The pure-Python driver adds client-side overhead to every query; benchmark
  results must record which implementation was used (`active_implementation`).
- If psycopg was imported before this module ran with a different
  implementation, `configure` raises instead of silently using the wrong driver.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_IMPL = "python"
DEFAULT_PG_BIN_DIR = r"C:\Program Files\PostgreSQL\18\bin"


def configure() -> str:
    """Select the psycopg implementation for this process. Returns its name."""
    load_dotenv(REPO_ROOT / ".env", override=False)          # real environment variables win
    impl = os.environ.setdefault("PSYCOPG_IMPL", DEFAULT_IMPL)
    if impl == "python":
        bin_dir = os.environ.get("PG_BIN_DIR", DEFAULT_PG_BIN_DIR)
        path = os.environ.get("PATH", "")
        if (Path(bin_dir) / "libpq.dll").exists() and bin_dir not in path.split(os.pathsep):
            os.environ["PATH"] = bin_dir + os.pathsep + path   # this process only
    if "psycopg" in sys.modules:
        loaded = sys.modules["psycopg"].pq.__impl__
        if loaded != impl:
            raise RuntimeError(f"psycopg was imported before secureaccess with implementation {loaded!r}, "
                               f"but PSYCOPG_IMPL={impl!r}; import secureaccess before psycopg")
    return impl


def active_implementation() -> dict[str, object]:
    """The psycopg implementation and libpq version in use (for results/env.json)."""
    import psycopg

    return {"psycopg": psycopg.__version__, "implementation": psycopg.pq.__impl__,
            "libpq_version": psycopg.pq.version()}
