"""Adapter for Strategy B (materialized closure, schema `rebac_closure`).

Purpose: thin, parameterized wrappers over the rebac_closure SQL functions.
Mutations return closure row counts (write amplification).

Known limitations:
- Current state only: the historical methods raise NotImplementedError
  (historical checks are served by Strategy A).
- Closure writes take a global advisory lock and require READ COMMITTED.
- Writes that bypass this adapter's mutations leave the closure stale until
  `rebuild()`.
"""

from __future__ import annotations

from datetime import datetime

import psycopg

from secureaccess.adapters.base import MutationResult, mapped_errors

_CURRENT_ONLY = "rebac_closure represents current state only; use Strategy A (rebac_cte) for historical checks"


class ClosureAdapter:
    name = "rebac_closure"

    def __init__(self, conn: psycopg.Connection) -> None:
        self.conn = conn

    # -- helpers ------------------------------------------------------------------
    def _ids(self, query: str, params: tuple[object, ...]) -> frozenset[int]:
        with mapped_errors():
            rows = self.conn.execute(query, params).fetchall()
        return frozenset(int(r[0]) for r in rows)

    def _mutate(self, query: str, params: tuple[object, ...]) -> MutationResult:
        with mapped_errors():
            row = self.conn.execute(query, params).fetchone()
        assert row is not None
        return MutationResult(int(row[0]), int(row[1]), int(row[2]), int(row[3]))

    # -- reads ----------------------------------------------------------------------
    def check(self, user_id: int, permission: str, object_type: str, object_id: int) -> bool:
        with mapped_errors():
            row = self.conn.execute("SELECT rebac_closure.check(%s, %s, %s, %s)",
                                    (user_id, permission, object_type, object_id)).fetchone()
        assert row is not None
        return bool(row[0])

    def lookup(self, user_id: int, permission: str, object_type: str) -> frozenset[int]:
        return self._ids("SELECT rebac_closure.lookup(%s, %s, %s)", (user_id, permission, object_type))

    def expand(self, permission: str, object_type: str, object_id: int) -> frozenset[int]:
        return self._ids("SELECT rebac_closure.expand(%s, %s, %s)", (permission, object_type, object_id))

    def check_at(self, user_id: int, permission: str, object_type: str, object_id: int, at: datetime) -> bool:
        raise NotImplementedError(_CURRENT_ONLY)

    def lookup_at(self, user_id: int, permission: str, object_type: str, at: datetime) -> frozenset[int]:
        raise NotImplementedError(_CURRENT_ONLY)

    def expand_at(self, permission: str, object_type: str, object_id: int, at: datetime) -> frozenset[int]:
        raise NotImplementedError(_CURRENT_ONLY)

    # -- mutations ------------------------------------------------------------------------
    def grant(self, object_type: str, object_id: int, relation: str,
              subject_type: str, subject_id: int, subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rebac_closure.grant_tuple(%s, %s, %s, %s, %s, %s)",
                            (object_type, object_id, relation, subject_type, subject_id, subject_relation))

    def revoke(self, object_type: str, object_id: int, relation: str,
               subject_type: str, subject_id: int, subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rebac_closure.revoke_tuple(%s, %s, %s, %s, %s, %s)",
                            (object_type, object_id, relation, subject_type, subject_id, subject_relation))

    def add_member(self, group_id: int, subject_type: str, subject_id: int,
                   subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rebac_closure.add_member(%s, %s, %s, %s)",
                            (group_id, subject_type, subject_id, subject_relation))

    def remove_member(self, group_id: int, subject_type: str, subject_id: int,
                      subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rebac_closure.remove_member(%s, %s, %s, %s)",
                            (group_id, subject_type, subject_id, subject_relation))

    def move(self, object_type: str, object_id: int, new_parent_id: int) -> MutationResult:
        return self._mutate("SELECT * FROM rebac_closure.move_object(%s, %s, %s)",
                            (object_type, object_id, new_parent_id))

    # -- maintenance ---------------------------------------------------------------------
    def rebuild(self) -> tuple[int, int]:
        """Full recomputation. Returns (rows_deleted, rows_inserted)."""
        row = self.conn.execute("SELECT * FROM rebac_closure.rebuild()").fetchone()
        assert row is not None
        return int(row[0]), int(row[1])

    def diff(self) -> list[tuple[str, int, str, str, int]]:
        """Rows by which the stored closure differs from a full recomputation (empty if consistent)."""
        return [tuple(r) for r in self.conn.execute(  # type: ignore[misc]
            "SELECT kind, user_id, permission, object_type, object_id FROM rebac_closure.diff() ORDER BY 1, 2, 3, 4, 5"
        ).fetchall()]
