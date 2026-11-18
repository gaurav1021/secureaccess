"""Phase 0 gate: connection check passes; migrations apply twice without error.

Also unit-tests the runner's append-only enforcement and the database
allow-list guard without touching a real database.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from secureaccess import db, driver
from secureaccess.migrations import ChecksumMismatch, discover, discover_repeatables, migrate


# --- no database needed -------------------------------------------------------

def test_allow_list_refuses_prototype_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PGDATABASE_DEV", "secureaccess")
    with pytest.raises(RuntimeError, match="refusing to connect"):
        db.database_name("dev")


def test_discover_rejects_bad_names(tmp_path: Path) -> None:
    (tmp_path / "1_bad.sql").write_text("SELECT 1;", encoding="utf-8")
    with pytest.raises(ValueError):
        discover(tmp_path)


def test_discover_checksum_ignores_line_endings(tmp_path: Path) -> None:
    (tmp_path / "001_a.sql").write_bytes(b"SELECT 1;\nSELECT 2;\n")
    lf = discover(tmp_path)[0].sha256
    (tmp_path / "001_a.sql").write_bytes(b"SELECT 1;\r\nSELECT 2;\r\n")
    assert discover(tmp_path)[0].sha256 == lf


def test_project_migrations_are_well_formed() -> None:
    migrations = discover()
    assert migrations, "no migrations found"
    versions = [m.version for m in migrations]
    assert versions == list(range(1, len(versions) + 1)), "versions must be contiguous from 001"


# --- database gate ------------------------------------------------------------

@pytest.mark.db
@pytest.mark.parametrize("target", ["dev", "bench"])
def test_connection(target: str) -> None:
    with db.connect(target) as conn:  # type: ignore[arg-type]
        row = conn.execute("SELECT current_database(), current_setting('server_version_num')::int").fetchone()
    assert row is not None
    assert row[0] == db.database_name(target)  # type: ignore[arg-type]
    assert row[1] >= 180000, "PostgreSQL 18 required"


@pytest.mark.db
@pytest.mark.parametrize("target", ["dev", "bench"])
def test_migrations_apply_twice(target: str) -> None:
    migrate(target)  # type: ignore[arg-type]  # first run: applies whatever is pending
    assert migrate(target) == []  # type: ignore[arg-type]  # second run: no-op


@pytest.mark.db
def test_migration_files_are_idempotent_raw() -> None:
    """Execute every migration and repeatable script twice directly; roll back so nothing persists."""
    with db.connect("dev") as conn:
        try:
            for text in [m.sql_text for m in discover()] + [r.sql_text for r in discover_repeatables()]:
                conn.execute(text.encode("utf-8"))
                conn.execute(text.encode("utf-8"))
        finally:
            conn.rollback()


@pytest.mark.db
def test_edited_migration_is_rejected(tmp_path: Path) -> None:
    """Simulate editing an applied migration: the runner must refuse."""
    for m in discover():
        (tmp_path / m.filename).write_text(m.sql_text, encoding="utf-8")
    migrate("dev", tmp_path)  # identical content: up to date
    first = discover(tmp_path)[0]
    first.path.write_text(first.sql_text + "\n-- edited\n", encoding="utf-8")
    with pytest.raises(ChecksumMismatch):
        migrate("dev", tmp_path)


def test_configured_psycopg_driver_is_active() -> None:
    """Every run uses the driver selected by secureaccess/driver.py (PSYCOPG_IMPL, default python)."""
    info = driver.active_implementation()
    assert info["implementation"] == os.environ["PSYCOPG_IMPL"]


def test_driver_refuses_a_mismatched_earlier_import() -> None:
    """psycopg imported first with another implementation must fail loudly, not run on the wrong driver."""
    other = "binary" if os.environ["PSYCOPG_IMPL"] == "python" else "python"
    code = ("import sys, types; fake = types.ModuleType('psycopg'); "
            f"fake.pq = types.SimpleNamespace(__impl__={other!r}); sys.modules['psycopg'] = fake; "
            "import secureaccess")
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          env={**os.environ}, cwd=Path(__file__).resolve().parent.parent)
    assert proc.returncode != 0 and "import secureaccess before psycopg" in proc.stderr


def test_repeatable_scripts_are_well_formed() -> None:
    keys = [r.key for r in discover_repeatables()]
    assert len(keys) == len(set(keys))
