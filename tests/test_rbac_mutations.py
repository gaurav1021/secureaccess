"""Strategy C (RBAC) maintenance: exact assignment-row counts on small graphs
(derived by hand in the comments), flattening of nested and cyclic groups,
concurrency, isolation, staleness/rebuild, the expressiveness metric and the
current-state-only API.

Counts are MutationResult(tuples_inserted, tuples_revoked, rbac_inserted,
rbac_deleted), where rbac rows are user_roles + role_permissions. Catalogue
rows (roles, permissions) are not counted, except that a new singleton role's
self-assignment is a user_roles row.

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
from secureaccess.adapters import MutationResult, RbacAdapter, RbacStats
from secureaccess.db import connect

pytestmark = pytest.mark.db

KEYS = [("user", 1), ("user", 2), ("group", 10), ("group", 11), ("group", 12),
        ("folder", 30), ("folder", 31), ("document", 40), ("document", 41)]


@pytest.fixture
def env(seed_ids: dict) -> Iterator[tuple[psycopg.Connection, RbacAdapter, IdMap]]:
    conn = connect("dev", autocommit=True)
    ids = create_entities(conn, KEYS)
    try:
        yield conn, RbacAdapter(conn), ids
        assert RbacAdapter(conn).diff() == []      # every test must leave incremental == full mapping
    finally:
        cleanup(conn, ids)
        conn.close()


def group_members(conn: psycopg.Connection, group_id: int) -> set[int]:
    """Users assigned to the group's role (flattened membership)."""
    return {r[0] for r in conn.execute(
        "SELECT ur.user_id FROM rbac.user_roles ur JOIN rbac.roles r ON r.role_id = ur.role_id "
        "WHERE r.role_kind = 'group' AND r.source_id = %s", (group_id,)).fetchall()}


def test_document_into_shared_folder(env: tuple[psycopg.Connection, RbacAdapter, IdMap]) -> None:
    """CLAUDE.md 4.6: adding a document to a shared folder inserts role_permissions for
    every role with access to that folder."""
    conn, rb, ids = env
    f, d, g10, g11, u2 = ids[("folder", 30)], ids[("document", 40)], ids[("group", 10)], ids[("group", 11)], ids[("user", 2)]
    # F#viewer -> G10#member: role(G10) gets F#viewer.
    assert rb.grant("folder", f, "viewer", "group", g10, "member") == MutationResult(1, 0, 1, 0)
    assert rb.grant("folder", f, "viewer", "group", g11, "member") == MutationResult(1, 0, 1, 0)
    # u2 edits F: new singleton role (self-assignment: 1) holding F#editor and F#viewer (2).
    assert rb.grant("folder", f, "editor", "user", u2) == MutationResult(1, 0, 3, 0)
    # D40 into F: D40#viewer -> F#viewer, whose roles are G10, G11 and u2's singleton: 3 rows.
    assert rb.grant("document", d, "parent", "folder", f) == MutationResult(1, 0, 3, 0)
    assert rb.check(u2, "viewer", "document", d) is True
    assert rb.check(u2, "editor", "document", d) is False      # only viewer inherits through parent


def test_nested_groups_are_flattened(env: tuple[psycopg.Connection, RbacAdapter, IdMap]) -> None:
    conn, rb, ids = env
    f, g10, g11, u1 = ids[("folder", 30)], ids[("group", 10)], ids[("group", 11)], ids[("user", 1)]
    assert rb.grant("folder", f, "viewer", "group", g10, "member") == MutationResult(1, 0, 1, 0)
    # G11 nested in G10; G11 has no members yet: nothing to assign.
    assert rb.add_member(g10, "group", g11, "member") == MutationResult(1, 0, 0, 0)
    # u1 joins G11: assigned to role(G11) and, flattened, role(G10): 2 rows; no permission changes.
    assert rb.add_member(g11, "user", u1) == MutationResult(1, 0, 2, 0)
    assert rb.check(u1, "viewer", "folder", f) is True
    assert rb.check(u1, "member", "group", g10) is True
    # Un-nest: u1 leaves role(G10) only.
    assert rb.remove_member(g10, "group", g11, "member") == MutationResult(0, 1, 0, 1)
    assert rb.check(u1, "viewer", "folder", f) is False
    assert group_members(conn, g11) == {u1} and group_members(conn, g10) == set()


def test_removing_one_of_two_membership_paths_keeps_flattened_role(
        env: tuple[psycopg.Connection, RbacAdapter, IdMap]) -> None:
    """u1 is in G10 directly AND through nested G11. Removing the direct membership must keep
    (u1, role(G10)): the scoped re-check has to walk G10's nested userset to find it."""
    conn, rb, ids = env
    g10, g11, u1, f = ids[("group", 10)], ids[("group", 11)], ids[("user", 1)], ids[("folder", 30)]
    assert rb.grant("folder", f, "viewer", "group", g10, "member") == MutationResult(1, 0, 1, 0)
    assert rb.add_member(g10, "group", g11, "member") == MutationResult(1, 0, 0, 0)
    assert rb.add_member(g11, "user", u1) == MutationResult(1, 0, 2, 0)          # roles G11 and G10
    assert rb.add_member(g10, "user", u1) == MutationResult(1, 0, 0, 0)          # already in G10's role
    assert rb.remove_member(g10, "user", u1) == MutationResult(0, 1, 0, 0)       # still in G10 via G11
    assert group_members(conn, g10) == {u1}
    assert rb.check(u1, "viewer", "folder", f) is True


def test_cyclic_groups_are_not_kept_alive(env: tuple[psycopg.Connection, RbacAdapter, IdMap]) -> None:
    """G10 and G11 contain each other. Breaking one direction must remove the flattened
    assignments that only the cycle supported."""
    conn, rb, ids = env
    g10, g11, u1, u2 = ids[("group", 10)], ids[("group", 11)], ids[("user", 1)], ids[("user", 2)]
    assert rb.add_member(g10, "group", g11, "member") == MutationResult(1, 0, 0, 0)
    assert rb.add_member(g11, "group", g10, "member") == MutationResult(1, 0, 0, 0)
    # u1 into G10: both roles (G11 contains G10): 2 rows. u2 into G11: both roles: 2 rows.
    assert rb.add_member(g10, "user", u1) == MutationResult(1, 0, 2, 0)
    assert rb.add_member(g11, "user", u2) == MutationResult(1, 0, 2, 0)
    assert group_members(conn, g10) == group_members(conn, g11) == {u1, u2}
    # G11 stops containing G10: u1 leaves role(G11); G10 still contains G11, so it keeps u2.
    assert rb.remove_member(g11, "group", g10, "member") == MutationResult(0, 1, 0, 1)
    assert group_members(conn, g11) == {u2} and group_members(conn, g10) == {u1, u2}


def test_revoke_one_of_two_paths_then_last(env: tuple[psycopg.Connection, RbacAdapter, IdMap]) -> None:
    conn, rb, ids = env
    d, g10, u1 = ids[("document", 40)], ids[("group", 10)], ids[("user", 1)]
    assert rb.add_member(g10, "user", u1) == MutationResult(1, 0, 1, 0)
    assert rb.grant("document", d, "viewer", "group", g10, "member") == MutationResult(1, 0, 1, 0)
    # Direct grant: singleton role (self-assignment) + D40#viewer: 2 rows.
    assert rb.grant("document", d, "viewer", "user", u1) == MutationResult(1, 0, 2, 0)
    # Revoke the direct path: the singleton role loses D40#viewer; access remains through G10.
    assert rb.revoke("document", d, "viewer", "user", u1) == MutationResult(0, 1, 0, 1)
    assert rb.check(u1, "viewer", "document", d) is True
    # Revoke the last path.
    assert rb.remove_member(g10, "user", u1) == MutationResult(0, 1, 0, 1)
    assert rb.check(u1, "viewer", "document", d) is False


def test_move_counts(env: tuple[psycopg.Connection, RbacAdapter, IdMap]) -> None:
    conn, rb, ids = env
    d, f30, f31, u1, u2 = ids[("document", 40)], ids[("folder", 30)], ids[("folder", 31)], ids[("user", 1)], ids[("user", 2)]
    assert rb.grant("folder", f30, "viewer", "user", u1) == MutationResult(1, 0, 2, 0)   # self + F30#viewer
    assert rb.grant("folder", f31, "viewer", "user", u2) == MutationResult(1, 0, 2, 0)
    assert rb.grant("document", d, "parent", "folder", f30) == MutationResult(1, 0, 1, 0)  # u1's role: D40#viewer
    # New parent first (+ u2's role on D40#viewer), then the old one revoked (- u1's role).
    assert rb.move("document", d, f31) == MutationResult(1, 1, 1, 1)
    assert rb.check(u2, "viewer", "document", d) is True
    assert rb.check(u1, "viewer", "document", d) is False


def test_writes_require_read_committed(env: tuple[psycopg.Connection, RbacAdapter, IdMap]) -> None:
    _, _, ids = env
    with connect("dev") as rr:
        rr.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        with pytest.raises(errors.InvalidTransactionState, match="READ COMMITTED"):
            RbacAdapter(rr).grant("document", ids[("document", 40)], "viewer", "user", ids[("user", 1)])
        rr.rollback()


def test_concurrent_maintainers_do_not_lose_assignments(env: tuple[psycopg.Connection, RbacAdapter, IdMap]) -> None:
    """T1 nests G11 in G10 (uncommitted); T2 adds u1 to G11. Without serialization, T2 would
    recompute role(G10) without the nesting and u1's flattened assignment to G10 would be lost."""
    conn, rb, ids = env
    g10, g11, u1 = ids[("group", 10)], ids[("group", 11)], ids[("user", 1)]
    with connect("dev") as t1, connect("dev") as t2:
        assert RbacAdapter(t1).add_member(g10, "group", g11, "member") == MutationResult(1, 0, 0, 0)
        pid2 = t2.info.backend_pid
        outcome: dict[str, MutationResult] = {}

        def second() -> None:
            outcome["t2"] = RbacAdapter(t2).add_member(g11, "user", u1)
            t2.commit()

        worker = threading.Thread(target=second)
        worker.start()
        for _ in range(500):   # wait until T2 is blocked on the RBAC writers' lock
            row = conn.execute("SELECT wait_event_type = 'Lock' FROM pg_stat_activity WHERE pid = %s", (pid2,)).fetchone()
            if row and row[0]:
                break
            time.sleep(0.01)
        else:
            pytest.fail("T2 never blocked on the RBAC write lock")
        t1.commit()
        worker.join(timeout=30)
        assert not worker.is_alive()
    assert outcome["t2"] == MutationResult(1, 0, 2, 0)      # T2 saw T1's nesting after the lock
    assert group_members(conn, g10) == {u1}


def test_raw_writes_leave_rbac_stale_until_rebuild(dev_conn: psycopg.Connection) -> None:
    ids = create_entities(dev_conn, [("user", 1), ("document", 40)])
    rb = RbacAdapter(dev_conn)
    u, d = ids[("user", 1)], ids[("document", 40)]
    dev_conn.execute(  # bypasses the rbac mutation functions
        "INSERT INTO public.relationship_tuples (object_type, object_id, relation, subject_type, subject_id) "
        "VALUES ('document', %s, 'viewer', 'user', %s)", (d, u))
    assert rb.check(u, "viewer", "document", d) is False
    assert rb.diff() == [("missing", "role_permission", "user", u, None, "document", d, "viewer")]
    assert rb.rebuild() == (0, 2)     # singleton self-assignment + D40#viewer
    assert rb.check(u, "viewer", "document", d) is True
    assert rb.diff() == []


def test_rebuild_removes_extra_rows(dev_conn: psycopg.Connection) -> None:
    ids = create_entities(dev_conn, [("user", 1), ("user", 2), ("group", 10), ("document", 40)])
    rb = RbacAdapter(dev_conn)
    u1, u2, g, d = ids[("user", 1)], ids[("user", 2)], ids[("group", 10)], ids[("document", 40)]
    rb.grant("document", d, "viewer", "user", u1)          # u1's singleton role exists, holds D40#viewer
    # Underived rows: u2 in the group's role, u2 in u1's singleton role, the group holding D40#viewer.
    dev_conn.execute("INSERT INTO rbac.roles (role_kind, source_id) VALUES ('group', %s)", (g,))
    dev_conn.execute("""INSERT INTO rbac.user_roles (user_id, role_id)
                        SELECT %s, r.role_id FROM rbac.roles r WHERE r.source_id IN (%s, %s)""", (u2, g, u1))
    dev_conn.execute("""INSERT INTO rbac.role_permissions (role_id, permission_id)
                        SELECT r.role_id, p.permission_id FROM rbac.roles r, rbac.permissions p
                         WHERE r.role_kind = 'group' AND r.source_id = %s AND p.object_id = %s""", (g, d))
    assert {(r[0], r[1]) for r in rb.diff()} == {("extra", "user_role"), ("extra", "role_permission")}
    assert len(rb.diff()) == 3
    assert rb.rebuild() == (3, 0)
    assert rb.diff() == []
    # The group's role lost every assignment: rebuild() also removes it from the catalogue.
    assert dev_conn.execute("SELECT count(*) FROM rbac.roles WHERE source_id = %s", (g,)).fetchone() == (0,)


def test_rebuild_is_safe_for_repeatable_read_readers(seed_ids: dict) -> None:
    """rebuild() applies only the difference (no TRUNCATE), so a REPEATABLE READ reader
    whose snapshot predates it keeps a consistent view."""
    g, doc = seed_ids[("user", "Gaurav")], seed_ids[("document", "Document 101")]
    with connect("dev") as reader, connect("dev", autocommit=True) as writer:
        reader.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        reader.execute("SELECT count(*) FROM public.users")       # snapshot taken
        RbacAdapter(writer).rebuild()                              # commits
        assert RbacAdapter(reader).check(g, "viewer", "document", doc) is True
        reader.rollback()


def test_current_state_only_and_validation(dev_conn: psycopg.Connection, seed_ids: dict) -> None:
    rb = RbacAdapter(dev_conn)
    g, doc = seed_ids[("user", "Gaurav")], seed_ids[("document", "Document 101")]
    assert rb.check(g, "viewer", "document", doc) is True
    with pytest.raises(NotImplementedError):
        rb.check_at(g, "viewer", "document", doc, None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="not defined"):
        rb.check(g, "member", "document", doc)


def test_seed_mapping_and_expressiveness(dev_conn: psycopg.Connection, seed_ids: dict) -> None:
    """Seed: groups engineering {Gaurav, Rahul} and hr {Priya}; engineering views Project
    Alpha, hr views Project Beta; Gaurav owns Alpha; Documents 101/102 are in Alpha/Beta.
    Roles: engineering, hr, Gaurav's singleton (direct owner grant).
    Permissions in use: Alpha owner/editor/viewer, Beta viewer, Doc 101 viewer, Doc 102 viewer = 6.
    user_roles: Gaurav-eng, Rahul-eng, Priya-hr, Gaurav-singleton = 4.
    role_permissions: eng {Alpha viewer, 101 viewer}, hr {Beta viewer, 102 viewer},
    Gaurav {Alpha owner, editor, viewer, 101 viewer} = 8."""
    rb = RbacAdapter(dev_conn)
    assert rb.diff() == []
    rb.rebuild()            # canonical catalogue (incremental maintenance never deletes roles)
    seed = set(seed_ids.values())
    stats = dev_conn.execute(
        """SELECT count(*) FILTER (WHERE r.role_kind = 'group'), count(*) FILTER (WHERE r.role_kind = 'user')
             FROM rbac.roles r WHERE r.source_id = ANY(%s)""", (list(seed),)).fetchone()
    assert stats == (2, 1)
    doc = seed_ids[("document", "Document 101")]
    assert [rb.check(seed_ids[("user", n)], "viewer", "document", doc) for n in ("Gaurav", "Rahul", "Priya")] \
        == [True, True, False]
    assert isinstance(rb.stats(), RbacStats)
