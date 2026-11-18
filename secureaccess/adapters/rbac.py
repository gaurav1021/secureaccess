"""Adapter for Strategy C (RBAC0 baseline, schema `rbac`).

Purpose: thin, parameterized wrappers over the rbac SQL functions. The ReBAC
graph is mapped to roles (one per group, plus a singleton role per user with
a direct grant), flattened user_roles and expanded role_permissions; see
sql/rbac/010_graph.sql. Mutations return assignment-row counts
(user_roles + role_permissions) as derived_inserted / derived_deleted.

Known limitations:
- Current state only: the historical methods raise NotImplementedError
  (historical checks are served by Strategy A).
- RBAC writes take a global advisory lock and require READ COMMITTED.
- Writes that bypass this adapter's mutations leave the RBAC tables stale
  until `rebuild()`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import psycopg

from secureaccess.adapters.base import MutationResult, mapped_errors

_CURRENT_ONLY = "rbac represents current state only; use Strategy A (rebac_cte) for historical checks"


@dataclass(frozen=True)
class RbacStats:
    """Expressiveness metric (CLAUDE.md 4.6): roles and assignments the mapping needs."""

    group_roles: int
    singleton_roles: int
    roles_with_permissions: int
    permissions: int
    user_role_assignments: int
    role_permission_assignments: int


class RbacAdapter:
    name = "rbac"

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
            row = self.conn.execute("SELECT rbac.check(%s, %s, %s, %s)",
                                    (user_id, permission, object_type, object_id)).fetchone()
        assert row is not None
        return bool(row[0])

    def lookup(self, user_id: int, permission: str, object_type: str) -> frozenset[int]:
        return self._ids("SELECT rbac.lookup(%s, %s, %s)", (user_id, permission, object_type))

    def expand(self, permission: str, object_type: str, object_id: int) -> frozenset[int]:
        return self._ids("SELECT rbac.expand(%s, %s, %s)", (permission, object_type, object_id))

    def check_at(self, user_id: int, permission: str, object_type: str, object_id: int, at: datetime) -> bool:
        raise NotImplementedError(_CURRENT_ONLY)

    def lookup_at(self, user_id: int, permission: str, object_type: str, at: datetime) -> frozenset[int]:
        raise NotImplementedError(_CURRENT_ONLY)

    def expand_at(self, permission: str, object_type: str, object_id: int, at: datetime) -> frozenset[int]:
        raise NotImplementedError(_CURRENT_ONLY)

    # -- mutations ------------------------------------------------------------------------
    def grant(self, object_type: str, object_id: int, relation: str,
              subject_type: str, subject_id: int, subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rbac.grant_tuple(%s, %s, %s, %s, %s, %s)",
                            (object_type, object_id, relation, subject_type, subject_id, subject_relation))

    def revoke(self, object_type: str, object_id: int, relation: str,
               subject_type: str, subject_id: int, subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rbac.revoke_tuple(%s, %s, %s, %s, %s, %s)",
                            (object_type, object_id, relation, subject_type, subject_id, subject_relation))

    def add_member(self, group_id: int, subject_type: str, subject_id: int,
                   subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rbac.add_member(%s, %s, %s, %s)",
                            (group_id, subject_type, subject_id, subject_relation))

    def remove_member(self, group_id: int, subject_type: str, subject_id: int,
                      subject_relation: str | None = None) -> MutationResult:
        return self._mutate("SELECT * FROM rbac.remove_member(%s, %s, %s, %s)",
                            (group_id, subject_type, subject_id, subject_relation))

    def move(self, object_type: str, object_id: int, new_parent_id: int) -> MutationResult:
        return self._mutate("SELECT * FROM rbac.move_object(%s, %s, %s)",
                            (object_type, object_id, new_parent_id))

    # -- maintenance and metrics -------------------------------------------------------------
    def rebuild(self) -> tuple[int, int]:
        """Full recomputation of the mapping. Returns (assignments_deleted, assignments_inserted)."""
        row = self.conn.execute("SELECT deleted, inserted FROM rbac.rebuild()").fetchone()
        assert row is not None
        return int(row[0]), int(row[1])

    def diff(self) -> list[tuple[object, ...]]:
        """Assignments by which the RBAC tables differ from the full mapping (empty if consistent)."""
        return [tuple(r) for r in self.conn.execute(
            "SELECT kind, assignment, role_kind, source_id, user_id, object_type, object_id, action "
            "FROM rbac.diff() ORDER BY 1, 2, 3, 4, 5, 6, 7, 8"
        ).fetchall()]

    def stats(self) -> RbacStats:
        row = self.conn.execute(
            "SELECT group_roles, singleton_roles, roles_with_permissions, permissions, "
            "user_role_assignments, role_permission_assignments FROM rbac.stats()"
        ).fetchone()
        assert row is not None
        return RbacStats(*(int(v) for v in row))
