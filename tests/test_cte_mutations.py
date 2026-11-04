"""Strategy A mutation semantics: grant / revoke / add_member / remove_member / move.

Uses an autocommit connection (one transaction per call), because validity
intervals are transaction-time stamped and a grant must commit before it can
be revoked. Test entities are fresh and removed afterwards.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator

import psycopg
import pytest
from psycopg import errors

from dbutil import IdMap, cleanup, create_entities
from secureaccess.adapters import CteAdapter, MutationResult, RevokeTimeConflict
from secureaccess.db import connect

pytestmark = pytest.mark.db

KEYS = [("user", 1), ("user", 2), ("group", 10), ("group", 11),
        ("folder", 30), ("folder", 31), ("folder", 32), ("document", 40)]


@pytest.fixture
def env(seed_ids: dict) -> Iterator[tuple[psycopg.Connection, CteAdapter, IdMap]]:
    conn = connect("dev", autocommit=True)
    ids = create_entities(conn, KEYS)
    try:
        yield conn, CteAdapter(conn), ids
    finally:
        cleanup(conn, ids)
        conn.close()


def versions(conn: psycopg.Connection, object_id: int, relation: str) -> list[tuple[object, ...]]:
    return conn.execute(
        """
        SELECT subject_type, subject_id, subject_relation, valid_from, valid_to
          FROM public.relationship_tuples
         WHERE object_id = %s AND relation = %s
         ORDER BY tuple_id
        """,
        (object_id, relation),
    ).fetchall()


def test_grant_is_idempotent(env: tuple[psycopg.Connection, CteAdapter, IdMap]) -> None:
    conn, cte, ids = env
    doc, u1 = ids[("document", 40)], ids[("user", 1)]
    assert cte.grant("document", doc, "viewer", "user", u1) == MutationResult(1, 0)
    assert cte.grant("document", doc, "viewer", "user", u1) == MutationResult(0, 0)
    assert len(versions(conn, doc, "viewer")) == 1
    assert cte.check(u1, "viewer", "document", doc) is True


def test_revoke_sets_valid_to_and_keeps_history(env: tuple[psycopg.Connection, CteAdapter, IdMap]) -> None:
    conn, cte, ids = env
    doc, u1 = ids[("document", 40)], ids[("user", 1)]
    cte.grant("document", doc, "viewer", "user", u1)
    (granted_at,) = conn.execute("SELECT clock_timestamp()").fetchone()  # type: ignore[misc]
    assert cte.revoke("document", doc, "viewer", "user", u1) == MutationResult(0, 1)
    assert cte.revoke("document", doc, "viewer", "user", u1) == MutationResult(0, 0)  # nothing active left
    rows = versions(conn, doc, "viewer")
    assert len(rows) == 1 and rows[0][4] is not None            # row kept, valid_to set
    assert cte.check(u1, "viewer", "document", doc) is False
    assert cte.check_at(u1, "viewer", "document", doc, granted_at) is True


def test_regrant_after_revoke(env: tuple[psycopg.Connection, CteAdapter, IdMap]) -> None:
    conn, cte, ids = env
    doc, u1 = ids[("document", 40)], ids[("user", 1)]
    cte.grant("document", doc, "viewer", "user", u1)
    cte.revoke("document", doc, "viewer", "user", u1)
    assert cte.grant("document", doc, "viewer", "user", u1) == MutationResult(1, 0)
    assert len(versions(conn, doc, "viewer")) == 2
    assert cte.check(u1, "viewer", "document", doc) is True


def test_revoke_in_granting_transaction_is_rejected(env: tuple[psycopg.Connection, CteAdapter, IdMap]) -> None:
    conn, _, ids = env
    doc, u1 = ids[("document", 40)], ids[("user", 1)]
    with connect("dev") as tx_conn:   # NOT autocommit: one transaction for both calls
        cte = CteAdapter(tx_conn)
        cte.grant("document", doc, "viewer", "user", u1)
        with pytest.raises(RevokeTimeConflict, match="in the transaction that granted it"):
            cte.revoke("document", doc, "viewer", "user", u1)
        tx_conn.rollback()
    assert versions(conn, doc, "viewer") == []


def test_revoke_by_transaction_started_before_grant(env: tuple[psycopg.Connection, CteAdapter, IdMap]) -> None:
    """Regression (Phase 3 review, finding 2): a READ COMMITTED transaction that began
    before the grant committed sees the grant, but cannot revoke it without inverting
    the interval. It must get a specific error, and a retry in a new transaction works."""
    conn, cte, ids = env
    doc, u1 = ids[("document", 40)], ids[("user", 1)]
    with connect("dev") as early:
        early.execute("SELECT 1")                         # early's transaction (and now()) starts here
        conn.execute("SELECT pg_sleep(0.01)")
        cte.grant("document", doc, "viewer", "user", u1)  # committed after early started
        with pytest.raises(RevokeTimeConflict, match="started before the transaction that granted it"):
            CteAdapter(early).revoke("document", doc, "viewer", "user", u1)
        early.rollback()
    assert cte.revoke("document", doc, "viewer", "user", u1) == MutationResult(0, 1)   # retry succeeds


def test_concurrent_moves_leave_exactly_one_parent(env: tuple[psycopg.Connection, CteAdapter, IdMap]) -> None:
    """Regression (Phase 3 review, finding 1): two concurrent moves of the same document
    used to leave two active parents. Moves now serialize on the object's row."""
    conn, cte, ids = env
    doc, f30, f31, f32 = ids[("document", 40)], ids[("folder", 30)], ids[("folder", 31)], ids[("folder", 32)]
    cte.grant("document", doc, "parent", "folder", f30)
    with connect("dev") as a, connect("dev") as b:
        assert CteAdapter(a).move("document", doc, f31) == MutationResult(1, 1)   # uncommitted, holds the lock
        b_pid = b.info.backend_pid
        outcome: dict[str, MutationResult] = {}

        def mover_b() -> None:
            outcome["b"] = CteAdapter(b).move("document", doc, f32)
            b.commit()

        worker = threading.Thread(target=mover_b)
        worker.start()
        # Wait until PostgreSQL reports B as blocked on a lock (no timing guesswork).
        for _ in range(500):
            waiting = conn.execute(
                "SELECT wait_event_type = 'Lock' FROM pg_stat_activity WHERE pid = %s", (b_pid,)
            ).fetchone()
            if waiting and waiting[0]:
                break
            time.sleep(0.01)
        else:
            pytest.fail("second mover never blocked on the first mover's lock")
        a.commit()
        worker.join(timeout=30)
        assert not worker.is_alive()

    active = [(r[0], r[1]) for r in versions(conn, doc, "parent") if r[4] is None]
    assert active == [("folder", f32)]                  # exactly one parent: the last mover's
    assert outcome["b"] == MutationResult(1, 1)         # B revoked A's parent and granted its own


def test_add_and_remove_member(env: tuple[psycopg.Connection, CteAdapter, IdMap]) -> None:
    _, cte, ids = env
    g10, g11, u1 = ids[("group", 10)], ids[("group", 11)], ids[("user", 1)]
    assert cte.add_member(g10, "user", u1) == MutationResult(1, 0)
    assert cte.add_member(g11, "group", g10, "member") == MutationResult(1, 0)   # nested group
    assert cte.check(u1, "member", "group", g11) is True
    assert cte.remove_member(g10, "user", u1) == MutationResult(0, 1)
    assert cte.check(u1, "member", "group", g11) is False
    assert cte.remove_member(g10, "user", u1) == MutationResult(0, 0)


def test_move_replaces_all_parents(env: tuple[psycopg.Connection, CteAdapter, IdMap]) -> None:
    conn, cte, ids = env
    doc, f30, f31, f32 = ids[("document", 40)], ids[("folder", 30)], ids[("folder", 31)], ids[("folder", 32)]
    u1, u2 = ids[("user", 1)], ids[("user", 2)]
    cte.grant("document", doc, "parent", "folder", f30)
    cte.grant("document", doc, "parent", "folder", f31)             # two parents
    cte.grant("folder", f30, "viewer", "user", u1)
    cte.grant("folder", f32, "viewer", "user", u2)
    assert cte.check(u1, "viewer", "document", doc) is True

    assert cte.move("document", doc, f32) == MutationResult(1, 2)   # both old parents revoked
    active = [r for r in versions(conn, doc, "parent") if r[4] is None]
    assert [(r[0], r[1]) for r in active] == [("folder", f32)]
    assert cte.check(u1, "viewer", "document", doc) is False
    assert cte.check(u2, "viewer", "document", doc) is True

    assert cte.move("document", doc, f32) == MutationResult(0, 0)   # already the sole parent: no-op


def test_move_to_one_of_current_parents(env: tuple[psycopg.Connection, CteAdapter, IdMap]) -> None:
    conn, cte, ids = env
    doc, f30, f31 = ids[("document", 40)], ids[("folder", 30)], ids[("folder", 31)]
    cte.grant("document", doc, "parent", "folder", f30)
    cte.grant("document", doc, "parent", "folder", f31)
    assert cte.move("document", doc, f31) == MutationResult(0, 1)   # keep f31, revoke f30
    active = [(r[0], r[1]) for r in versions(conn, doc, "parent") if r[4] is None]
    assert active == [("folder", f31)]


def test_move_handover_is_gap_free(env: tuple[psycopg.Connection, CteAdapter, IdMap]) -> None:
    conn, cte, ids = env
    doc, f30, f31 = ids[("document", 40)], ids[("folder", 30)], ids[("folder", 31)]
    cte.grant("document", doc, "parent", "folder", f30)
    cte.move("document", doc, f31)
    rows = versions(conn, doc, "parent")
    old = next(r for r in rows if r[1] == f30)
    new = next(r for r in rows if r[1] == f31)
    assert old[4] == new[3]   # old.valid_to == new.valid_from: no gap, no overlap


def test_invalid_inputs(env: tuple[psycopg.Connection, CteAdapter, IdMap]) -> None:
    _, cte, ids = env
    doc, u1 = ids[("document", 40)], ids[("user", 1)]
    with pytest.raises(ValueError, match="not defined"):
        cte.check(u1, "member", "document", doc)
    with pytest.raises(ValueError, match="not defined"):
        cte.expand("admin", "folder", ids[("folder", 30)])
    with pytest.raises(ValueError, match="requires a timestamp"):
        cte.check_at(u1, "viewer", "document", doc, None)  # type: ignore[arg-type]
    with pytest.raises(errors.ForeignKeyViolation):
        cte.grant("document", doc, "member", "user", u1)       # relation not in namespace
