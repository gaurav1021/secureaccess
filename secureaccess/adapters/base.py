"""Strategy-agnostic adapter interface (CLAUDE.md 4.3).

Purpose: every strategy (rebac_cte, rebac_closure, rbac) is wrapped by an
adapter exposing the same methods, so tests and benchmarks never depend on a
particular strategy's SQL.

Error mapping (SQLSTATE -> Python):
    54000 program_limit_exceeded  -> DepthLimitExceeded
    22023 invalid_parameter_value -> ValueError (e.g. undefined relation)
    55000 object_not_in_prerequisite_state -> RevokeTimeConflict

Transactions: adapters never commit or roll back. The caller owns the
connection's transaction mode (autocommit for one transaction per operation).

Known limitations:
- Historical methods (`check_at`, `expand_at`, `lookup_at`) are optional; a
  strategy that only represents current state raises NotImplementedError.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from psycopg import errors


class DepthLimitExceeded(RuntimeError):
    """The evaluation hit the configured depth limit; the result is indeterminate."""


class RevokeTimeConflict(RuntimeError):
    """Revocation would produce an empty or inverted validity interval.

    Raised when the tuple was granted in the same transaction, or when the
    revoking transaction started before the granting one (retry in a new
    transaction). Timestamps are transaction start times.
    """


@dataclass(frozen=True)
class MutationResult:
    """Rows written by one mutation.

    derived_inserted / derived_deleted count rows of the strategy's derived
    structure (write amplification): closure rows for rebac_closure, assignment
    rows (user_roles + role_permissions) for rbac, None for rebac_cte, which
    derives nothing.
    """

    tuples_inserted: int
    tuples_revoked: int
    derived_inserted: int | None = None
    derived_deleted: int | None = None


@contextmanager
def mapped_errors() -> Iterator[None]:
    """Translate the project's SQLSTATEs into Python exceptions."""
    try:
        yield
    except errors.ProgramLimitExceeded as exc:
        raise DepthLimitExceeded(str(exc)) from exc
    except errors.InvalidParameterValue as exc:
        raise ValueError(str(exc)) from exc
    except errors.ObjectNotInPrerequisiteState as exc:
        raise RevokeTimeConflict(str(exc)) from exc


class Authorizer(Protocol):
    """The common interface every strategy adapter implements."""

    name: str

    # -- reads ------------------------------------------------------------------
    def check(self, user_id: int, permission: str, object_type: str, object_id: int) -> bool: ...
    def lookup(self, user_id: int, permission: str, object_type: str) -> frozenset[int]: ...
    def expand(self, permission: str, object_type: str, object_id: int) -> frozenset[int]: ...

    # -- historical reads (optional) ------------------------------------------------
    def check_at(self, user_id: int, permission: str, object_type: str, object_id: int, at: datetime) -> bool: ...
    def lookup_at(self, user_id: int, permission: str, object_type: str, at: datetime) -> frozenset[int]: ...
    def expand_at(self, permission: str, object_type: str, object_id: int, at: datetime) -> frozenset[int]: ...

    # -- mutations ---------------------------------------------------------------------
    def grant(self, object_type: str, object_id: int, relation: str,
              subject_type: str, subject_id: int, subject_relation: str | None = None) -> MutationResult: ...
    def revoke(self, object_type: str, object_id: int, relation: str,
               subject_type: str, subject_id: int, subject_relation: str | None = None) -> MutationResult: ...
    def add_member(self, group_id: int, subject_type: str, subject_id: int,
                   subject_relation: str | None = None) -> MutationResult: ...
    def remove_member(self, group_id: int, subject_type: str, subject_id: int,
                      subject_relation: str | None = None) -> MutationResult: ...
    def move(self, object_type: str, object_id: int, new_parent_id: int) -> MutationResult: ...
