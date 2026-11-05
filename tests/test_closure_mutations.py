"""Strategy B maintenance: exact closure row counts on small graphs (derived by
hand in the comments), the cyclic case that defeats path counting, concurrency,
isolation, staleness/rebuild, and the current-state-only API.

Committing tests use an autocommit connection, fresh entities and cleanup.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator

import psycopg
import pytest
from psycopg import errors

from dbutil import IdMap, cleanup, create_entities
from secureaccess.adapters import ClosureAdapter, MutationResult
from secureaccess.db import connect

pytestmark = pytest.mark.db

KEYS = [("user", 1), ("user", 2), ("group", 10), ("group", 11), ("group", 12),
        ("folder", 30), ("folder", 31), ("document", 40), ("document", 41)]


@pytest.fixture
def env(seed_ids: dict) -> Iterator[tuple[psycopg.Connection, ClosureAdapter, IdMap]]:
    conn = connect("dev", autocommit=True)
    ids = create_entities(conn, KEYS)
    try:
        yield conn, ClosureAdapter(conn), ids
        assert ClosureAdapter(conn).diff() == []      # every test must leave incremental == rebuild
    finally:
        cleanup(conn, ids)
        conn.close()


def rows_for(conn: psycopg.Connection, user_id: int) -> set[tuple[str, str, int]]:
    return set(conn.execute(
        "SELECT permission, object_type, object_id FROM rebac_closure.closure WHERE user_id = %s", (user_id,)
    ).fetchall())


def test_counts_folder_inheritance(env: tuple[psycopg.Connection, ClosureAdapter, IdMap]) -> None:
    conn, cl, ids = env
    f, d40, d41, g, u1, u2 = (ids[("folder", 30)], ids[("document", 40)], ids[("document", 41)],
                              ids[("group", 10)], ids[("user", 1)], ids[("user", 2)])
    # Documents into folder: TTU edge doc#viewer -> folder#viewer; folder has no viewers yet.
    assert cl.grant("document", d40, "parent", "folder", f) == MutationResult(1, 0, 0, 0)
    assert cl.grant("document", d41, "parent", "folder", f) == MutationResult(1, 0, 0, 0)
    # Group views folder; group has no members yet.
    assert cl.grant("folder", f, "viewer", "group", g, "member") == MutationResult(1, 0, 0, 0)
    # u1 joins: ancestors(group#member) = {group#member, folder#viewer, d40#viewer, d41#viewer} -> 4 rows.
    assert cl.add_member(g, "user", u1) == MutationResult(1, 0, 4, 0)
    # u2 edits folder: ancestors(folder#editor) = {folder#editor, folder#viewer, d40#viewer, d41#viewer} -> 4.
    assert cl.grant("folder", f, "editor", "user", u2) == MutationResult(1, 0, 4, 0)
    assert rows_for(conn, u2) == {("editor", "folder", f), ("viewer", "folder", f),
                                  ("viewer", "document", d40), ("viewer", "document", d41)}
    # Duplicate grant: no tuple, no closure rows.
    assert cl.grant("folder", f, "editor", "user", u2) == MutationResult(0, 0, 0, 0)


def test_revoke_one_of_two_paths_then_last(env: tuple[psycopg.Connection, ClosureAdapter, IdMap]) -> None:
    conn, cl, ids = env
    f, d40, g, u1 = ids[("folder", 30)], ids[("document", 40)], ids[("group", 10)], ids[("user", 1)]
    cl.grant("document", d40, "parent", "folder", f)
    cl.grant("folder", f, "viewer", "group", g, "member")
    cl.add_member(g, "user", u1)                                       # 3 rows: g#member, f#viewer, d40#viewer
    assert cl.grant("folder", f, "viewer", "user", u1) == MutationResult(1, 0, 0, 0)  # second path, nothing new
    # Revoke the direct path: candidates {f#viewer, d40#viewer} x {u1}; both rederived via the group.
    assert cl.revoke("folder", f, "viewer", "user", u1) == MutationResult(0, 1, 0, 0)
    assert len(rows_for(conn, u1)) == 3
    # Revoke the last path: candidates {g#member, f#viewer, d40#viewer} x {u1}; none rederivable.
    assert cl.remove_member(g, "user", u1) == MutationResult(0, 1, 0, 3)
    assert rows_for(conn, u1) == set()


def test_cycle_is_not_kept_alive_by_mutual_support(env: tuple[psycopg.Connection, ClosureAdapter, IdMap]) -> None:
    """The case where path counting is unsound: A contains B, B contains A."""
    conn, cl, ids = env
    a, b, f, u1 = ids[("group", 10)], ids[("group", 11)], ids[("folder", 30)], ids[("user", 1)]
    cl.add_member(a, "group", b, "member")
    cl.add_member(b, "group", a, "member")
    cl.grant("folder", f, "viewer", "group", a, "member")
    assert cl.add_member(a, "user", u1) == MutationResult(1, 0, 3, 0)  # a#member, b#member, f#viewer
    # Removing u1 from A: candidates {a#member, b#member, f#viewer} x {u1}. Each candidate is supported
    # only by another candidate (a <-> b), so none is rederived: all 3 rows go.
    assert cl.remove_member(a, "user", u1) == MutationResult(0, 1, 0, 3)
    assert rows_for(conn, u1) == set()


def test_diamond_keeps_alternative_path(env: tuple[psycopg.Connection, ClosureAdapter, IdMap]) -> None:
    conn, cl, ids = env
    g1, g2, g3, f, u1 = ids[("group", 10)], ids[("group", 11)], ids[("group", 12)], ids[("folder", 30)], ids[("user", 1)]
    cl.add_member(g3, "group", g1, "member")
    cl.add_member(g3, "group", g2, "member")
    cl.grant("folder", f, "viewer", "group", g3, "member")
    cl.add_member(g1, "user", u1)        # g1, g3, f#viewer
    cl.add_member(g2, "user", u1)        # adds g2 only
    # Remove u1 from g1: candidates {g1, g3, f#viewer}; g3 rederived via g2, f#viewer via g3; only g1 goes.
    assert cl.remove_member(g1, "user", u1) == MutationResult(0, 1, 0, 1)
    assert rows_for(conn, u1) == {("member", "group", g2), ("member", "group", g3), ("viewer", "folder", f)}


def test_move_counts(env: tuple[psycopg.Connection, ClosureAdapter, IdMap]) -> None:
    conn, cl, ids = env
    d40, f30, f31, u1, u2 = ids[("document", 40)], ids[("folder", 30)], ids[("folder", 31)], ids[("user", 1)], ids[("user", 2)]
    cl.grant("folder", f30, "viewer", "user", u1)
    cl.grant("folder", f31, "viewer", "user", u2)
    assert cl.grant("document", d40, "parent", "folder", f30) == MutationResult(1, 0, 1, 0)   # u1 views d40
    # Move: new parent first (+ u2 on d40), then old parent revoked (- u1 on d40).
    assert cl.move("document", d40, f31) == MutationResult(1, 1, 1, 1)
    assert ("viewer", "document", d40) in rows_for(conn, u2)
    assert ("viewer", "document", d40) not in rows_for(conn, u1)


def test_writes_require_read_committed(env: tuple[psycopg.Connection, ClosureAdapter, IdMap]) -> None:
    _, _, ids = env
    with connect("dev") as rr:
        rr.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        with pytest.raises(errors.InvalidTransactionState, match="READ COMMITTED"):
            ClosureAdapter(rr).grant("document", ids[("document", 40)], "viewer", "user", ids[("user", 1)])
        rr.rollback()


def test_concurrent_maintainers_do_not_lose_rows(env: tuple[psycopg.Connection, ClosureAdapter, IdMap]) -> None:
    """T1 adds u1 to G (uncommitted); T2 grants G#member viewer on F. Without serialization, T2 would
    read users(G) without u1 and (u1, viewer, F) would be lost after both commit."""
    conn, cl, ids = env
    g, f, u1 = ids[("group", 10)], ids[("folder", 30)], ids[("user", 1)]
    with connect("dev") as t1, connect("dev") as t2:
        assert ClosureAdapter(t1).add_member(g, "user", u1).closure_inserted == 1
        pid2 = t2.info.backend_pid
        outcome: dict[str, MutationResult] = {}

        def second() -> None:
            outcome["t2"] = ClosureAdapter(t2).grant("folder", f, "viewer", "group", g, "member")
            t2.commit()

        worker = threading.Thread(target=second)
        worker.start()
        for _ in range(500):   # wait until T2 is blocked on the closure writers' lock
            row = conn.execute("SELECT wait_event_type = 'Lock' FROM pg_stat_activity WHERE pid = %s", (pid2,)).fetchone()
            if row and row[0]:
                break
            time.sleep(0.01)
        else:
            pytest.fail("T2 never blocked on the closure write lock")
        t1.commit()
        worker.join(timeout=30)
        assert not worker.is_alive()
    assert outcome["t2"] == MutationResult(1, 0, 1, 0)      # T2 saw T1's member after the lock
    assert ("viewer", "folder", f) in rows_for(conn, u1)


def test_raw_writes_leave_closure_stale_until_rebuild(dev_conn: psycopg.Connection) -> None:
    ids = create_entities(dev_conn, [("user", 1), ("document", 40)])
    cl = ClosureAdapter(dev_conn)
    dev_conn.execute(  # bypasses the closure mutation functions
        "INSERT INTO public.relationship_tuples (object_type, object_id, relation, subject_type, subject_id) "
        "VALUES ('document', %s, 'viewer', 'user', %s)", (ids[("document", 40)], ids[("user", 1)]))
    assert cl.check(ids[("user", 1)], "viewer", "document", ids[("document", 40)]) is False
    assert cl.diff() == [("missing", ids[("user", 1)], "viewer", "document", ids[("document", 40)])]
    deleted, inserted = cl.rebuild()
    assert inserted == deleted + 1
    assert cl.check(ids[("user", 1)], "viewer", "document", ids[("document", 40)]) is True


def test_current_state_only_and_validation(dev_conn: psycopg.Connection, seed_ids: dict) -> None:
    cl = ClosureAdapter(dev_conn)
    g, doc = seed_ids[("user", "Gaurav")], seed_ids[("document", "Document 101")]
    assert cl.check(g, "viewer", "document", doc) is True
    with pytest.raises(NotImplementedError):
        cl.check_at(g, "viewer", "document", doc, None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="not defined"):
        cl.check(g, "member", "document", doc)


def test_seed_closure_is_consistent(dev_conn: psycopg.Connection, seed_ids: dict) -> None:
    assert ClosureAdapter(dev_conn).diff() == []
