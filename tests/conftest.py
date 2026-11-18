"""Shared pytest fixtures.

DB-backed tests fail loudly (not skip) when `.env` is not configured, so a
gate can never pass by silently skipping its database checks.
"""

from __future__ import annotations

from collections.abc import Iterator

import secureaccess  # noqa: F401  # first: selects the psycopg driver (secureaccess/driver.py)

import psycopg  # noqa: E402
import pytest  # noqa: E402

from secureaccess.db import connect
from secureaccess.migrations import migrate
from secureaccess.seed import seed


@pytest.fixture(scope="session")
def seed_ids() -> dict[tuple[str, str], int]:
    """Bring secureaccess_dev to the current schema and seed state (both idempotent)."""
    migrate("dev")
    with connect("dev") as conn:
        return seed(conn)


@pytest.fixture
def dev_conn(seed_ids: dict[tuple[str, str], int]) -> Iterator[psycopg.Connection]:
    """Connection to secureaccess_dev inside a transaction that is always rolled back."""
    conn = connect("dev")
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()
