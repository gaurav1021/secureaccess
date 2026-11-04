"""Shared pytest fixtures.

DB-backed tests fail loudly (not skip) when `.env` is not configured, so a
gate can never pass by silently skipping its database checks.
"""

from __future__ import annotations

from collections.abc import Iterator

import psycopg
import pytest

from secureaccess.db import connect


@pytest.fixture
def dev_conn() -> Iterator[psycopg.Connection]:
    """Connection to secureaccess_dev inside a transaction that is always rolled back."""
    conn = connect("dev")
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()
