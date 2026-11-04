"""Adapter for Strategy A (recursive CTE, schema `rebac_cte`).

Purpose: thin, parameterized wrappers over the rebac_cte SQL functions.

Known limitations: see sql/rebac_cte/*.sql headers (union-only rewrites, depth
limit raises DepthLimitExceeded, timestamps are transaction start time).
"""

from __future__ import annotations

from datetime import datetime

import psycopg

from secureaccess.adapters.base import MutationResult, mapped_errors


class CteAdapter:
    name = "rebac_cte"

    def __init__(self, conn: psycopg.Connection) -> None:
        self.conn = conn

    # -- helpers ------------------------------------------------------------------
    def _scalar(self, query: str, params: tuple[object, ...]) -> object:
        with mapped_errors():
            row = self.conn.execute(query, params).fetchone()
        assert row is not None
        return row[0]

    def _ids(self, query: str, params: tuple[object, ...]) -> frozenset[int]:
        with mapped_errors():
            rows = self.conn.execute(query, params).fetchall()
        return frozenset(int(r[0]) for r in rows)

    def _mutate(self, query: str, params: tuple[object, ...]) -> MutationResult:
        with mapped_errors():
            row = self.conn.execute(query, params).fetchone()
        assert row is not None
        return MutationResult(tuples_inserted=int(row[0]), tuples_revoked=int(row[1]))

    # -- reads ----------------------------------------------------------------------
    def check(self, user_id: int, permission: str, object_type: str, object_id: int) -> bool:
        return bool(self._scalar("SELECT rebac_cte.check(%s, %s, %s, %s)",
                                 (user_id, permission, object_type, object_id)))

    def check_at(self, user_id: int, permission: str, object_type: str, object_id: int, at: datetime) -> bool:
        return bool(self._scalar("SELECT rebac_cte.check_at(%s, %s, %s, %s, %s)",
                                 (user_id, permission, object_type, object_id, at)))

    def lookup(self, user_id: int, permission: str, object_type: str) -> frozenset[int]:
        return self._ids("SELECT rebac_cte.lookup(%s, %s, %s)", (user_id, permission, object_type))

    def lookup_at(self, user_id: int, permission: str, object_type: str, at: datetime) -> frozenset[int]:
        return self._ids("SELECT rebac_cte.lookup_at(%s, %s, %s, %s)", (user_id, permission, object_type, at))

    def expand(self, permission: str, object_type: str, object_id: int) -> frozenset[int]:
        return self._ids("SELECT rebac_cte.expand(%s, %s, %s)", (permission, object_type, object_id))

    def expand_at(self, permission: str, object_type: str, object_id: int, at: datetime) -> frozenset[int]:
        return self._ids("SELECT rebac_cte.expand_at(%s, %s, %s, %s)", (permission, object_type, object_id, at))

    def min_depth(self, user_id: int, permission: str, object_type: str, object_id: int,
                  at: datetime | None = None) -> int | None:
        value = self._scalar("SELECT rebac_cte.min_depth(%s, %s, %s, %s, %s)",
                             (user_id, permission, object_type, object_id, at))
        return None if value is None else int(value)  # type: ignore[call-overload]

    # -- mutations ------------------------------------------------------------------------
    def grant(self, object_type: str, object_id: int, relation: str,
              subject_type: str, subject_id: int, subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rebac_cte.grant_tuple(%s, %s, %s, %s, %s, %s)",
                            (object_type, object_id, relation, subject_type, subject_id, subject_relation))

    def revoke(self, object_type: str, object_id: int, relation: str,
               subject_type: str, subject_id: int, subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rebac_cte.revoke_tuple(%s, %s, %s, %s, %s, %s)",
                            (object_type, object_id, relation, subject_type, subject_id, subject_relation))

    def add_member(self, group_id: int, subject_type: str, subject_id: int,
                   subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rebac_cte.add_member(%s, %s, %s, %s)",
                            (group_id, subject_type, subject_id, subject_relation))

    def remove_member(self, group_id: int, subject_type: str, subject_id: int,
                      subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rebac_cte.remove_member(%s, %s, %s, %s)",
                            (group_id, subject_type, subject_id, subject_relation))

    def move(self, object_type: str, object_id: int, new_parent_id: int) -> MutationResult:
        return self._mutate("SELECT * FROM rebac_cte.move_object(%s, %s, %s)",
                            (object_type, object_id, new_parent_id))
