"""Phase 1 gate: schema constraints reject invalid data; namespace config and seed are as specified.

Every test runs in a transaction that is rolled back (fixture `dev_conn`), so
the seed data in secureaccess_dev is never modified. Each expected failure is
wrapped in a savepoint (`conn.transaction()`) so the outer transaction stays usable.
"""

from __future__ import annotations

from typing import Any

import psycopg
import pytest
from psycopg import errors

pytestmark = pytest.mark.db

Conn = psycopg.Connection


# --- helpers ------------------------------------------------------------------

def scalar(conn: Conn, query: str, params: tuple[Any, ...] = ()) -> Any:
    row = conn.execute(query, params).fetchone()
    assert row is not None
    return row[0]


def expect_error(conn: Conn, exc: type[Exception], query: str, params: tuple[Any, ...] = ()) -> None:
    """Assert that `query` raises `exc`, rolling back only to a savepoint."""
    with pytest.raises(exc):
        with conn.transaction():
            conn.execute(query, params)


INSERT_TUPLE = """
    INSERT INTO public.relationship_tuples
        (object_type, object_id, relation, subject_type, subject_id, subject_relation)
    VALUES (%s, %s, %s, %s, %s, %s)
"""

INSERT_TUPLE_TIMED = """
    INSERT INTO public.relationship_tuples
        (object_type, object_id, relation, subject_type, subject_id, subject_relation, valid_from, valid_to)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""

INSERT_REWRITE = """
    INSERT INTO public.namespace_rewrites
        (object_type, relation, rewrite_kind, computed_relation, tupleset_relation, ttu_relation)
    VALUES (%s, %s, %s, %s, %s, %s)
"""


@pytest.fixture
def ents(dev_conn: Conn) -> dict[str, int]:
    """Fresh entities created inside the rolled-back test transaction."""
    return {
        "user": scalar(dev_conn, "SELECT public.create_user(%s)", ("t_user",)),
        "user2": scalar(dev_conn, "SELECT public.create_user(%s)", ("t_user2",)),
        "group": scalar(dev_conn, "SELECT public.create_group(%s)", ("t_group",)),
        "folder": scalar(dev_conn, "SELECT public.create_object('folder', %s)", ("t_folder",)),
        "document": scalar(dev_conn, "SELECT public.create_object('document', %s)", ("t_doc",)),
    }


def unused_id(conn: Conn) -> int:
    return int(scalar(conn, "SELECT COALESCE(MAX(entity_id), 0) + 1000000 FROM public.entities"))


# --- entities registry and typed tables -----------------------------------------

def test_entity_type_restricted(dev_conn: Conn) -> None:
    expect_error(dev_conn, errors.CheckViolation,
                 "INSERT INTO public.entities (entity_type) VALUES ('widget')")


def test_ids_come_from_one_global_sequence(ents: dict[str, int]) -> None:
    assert len(set(ents.values())) == len(ents)


def test_entity_id_never_reused_across_types(dev_conn: Conn, ents: dict[str, int]) -> None:
    # Explicitly reusing a group's ID for a user must fail even though (user, id) is a new PK.
    expect_error(dev_conn, errors.UniqueViolation,
                 "INSERT INTO public.entities (entity_type, entity_id) VALUES ('user', %s)", (ents["group"],))


def test_users_type_column_pinned(dev_conn: Conn, ents: dict[str, int]) -> None:
    expect_error(dev_conn, errors.CheckViolation,
                 "INSERT INTO public.users (user_id, entity_type, display_name) VALUES (%s, 'group', 'x')",
                 (ents["group"],))


def test_groups_type_column_pinned(dev_conn: Conn, ents: dict[str, int]) -> None:
    expect_error(dev_conn, errors.CheckViolation,
                 "INSERT INTO public.groups (group_id, entity_type, display_name) VALUES (%s, 'user', 'x')",
                 (ents["user"],))


def test_objects_type_restricted(dev_conn: Conn, ents: dict[str, int]) -> None:
    expect_error(dev_conn, errors.CheckViolation,
                 "INSERT INTO public.objects (object_id, object_type, display_name) VALUES (%s, 'user', 'x')",
                 (ents["user"],))


def test_user_row_requires_entity(dev_conn: Conn) -> None:
    expect_error(dev_conn, errors.ForeignKeyViolation,
                 "INSERT INTO public.users (user_id, display_name) VALUES (%s, 'ghost')", (unused_id(dev_conn),))


def test_user_row_cannot_point_at_group_entity(dev_conn: Conn, ents: dict[str, int]) -> None:
    # ('user', <group id>) does not exist in entities.
    expect_error(dev_conn, errors.ForeignKeyViolation,
                 "INSERT INTO public.users (user_id, display_name) VALUES (%s, 'imposter')", (ents["group"],))


def test_object_row_type_must_match_entity(dev_conn: Conn, ents: dict[str, int]) -> None:
    # A folder entity cannot be registered as a document.
    expect_error(dev_conn, errors.UniqueViolation,  # object_id PK already taken by the folder's row
                 "INSERT INTO public.objects (object_id, object_type, display_name) VALUES (%s, 'document', 'x')",
                 (ents["folder"],))
    new_folder_entity = scalar(dev_conn, "INSERT INTO public.entities (entity_type) VALUES ('folder') RETURNING entity_id")
    expect_error(dev_conn, errors.ForeignKeyViolation,
                 "INSERT INTO public.objects (object_id, object_type, display_name) VALUES (%s, 'document', 'x')",
                 (new_folder_entity,))


def test_create_object_rejects_bad_type(dev_conn: Conn) -> None:
    expect_error(dev_conn, errors.CheckViolation, "SELECT public.create_object('user', 'x')")


# --- relationship tuples: referential integrity ---------------------------------

def test_valid_tuple_accepted(dev_conn: Conn, ents: dict[str, int]) -> None:
    dev_conn.execute(INSERT_TUPLE, ("document", ents["document"], "viewer", "user", ents["user"], None))
    dev_conn.execute(INSERT_TUPLE, ("folder", ents["folder"], "viewer", "group", ents["group"], "member"))


def test_dangling_object_rejected(dev_conn: Conn, ents: dict[str, int]) -> None:
    expect_error(dev_conn, errors.ForeignKeyViolation, INSERT_TUPLE,
                 ("document", unused_id(dev_conn), "viewer", "user", ents["user"], None))


def test_dangling_subject_rejected(dev_conn: Conn, ents: dict[str, int]) -> None:
    expect_error(dev_conn, errors.ForeignKeyViolation, INSERT_TUPLE,
                 ("document", ents["document"], "viewer", "user", unused_id(dev_conn), None))


def test_object_type_must_match_entity(dev_conn: Conn, ents: dict[str, int]) -> None:
    # A folder's ID used as a document.
    expect_error(dev_conn, errors.ForeignKeyViolation, INSERT_TUPLE,
                 ("document", ents["folder"], "viewer", "user", ents["user"], None))


def test_subject_type_must_match_entity(dev_conn: Conn, ents: dict[str, int]) -> None:
    # A group's ID used as a user.
    expect_error(dev_conn, errors.ForeignKeyViolation, INSERT_TUPLE,
                 ("document", ents["document"], "viewer", "user", ents["group"], None))


@pytest.mark.parametrize(("object_type", "relation"), [
    ("document", "member"),   # member is a group relation
    ("group", "viewer"),      # viewer is not a group relation
    ("folder", "admin"),      # undefined everywhere
])
def test_invalid_relation_rejected(dev_conn: Conn, ents: dict[str, int], object_type: str, relation: str) -> None:
    expect_error(dev_conn, errors.ForeignKeyViolation, INSERT_TUPLE,
                 (object_type, ents[object_type], relation, "user", ents["user"], None))


@pytest.mark.parametrize(("subject_type", "subject_relation"), [
    ("group", "owner"),   # groups have no owner relation
    ("user", "member"),   # users have no relations at all
    ("folder", "member"),
])
def test_invalid_subject_relation_rejected(dev_conn: Conn, ents: dict[str, int],
                                           subject_type: str, subject_relation: str) -> None:
    expect_error(dev_conn, errors.ForeignKeyViolation, INSERT_TUPLE,
                 ("document", ents["document"], "viewer", subject_type, ents[subject_type], subject_relation))


def test_entity_referenced_by_typed_row_cannot_be_deleted(dev_conn: Conn, ents: dict[str, int]) -> None:
    # ON DELETE RESTRICT raises restrict_violation (SQLSTATE 23001), not foreign_key_violation.
    with pytest.raises(errors.RestrictViolation, match="users_entity_fk"):
        with dev_conn.transaction():
            dev_conn.execute("DELETE FROM public.entities WHERE entity_type = 'user' AND entity_id = %s",
                             (ents["user"],))


def test_entity_referenced_by_tuple_cannot_be_deleted(dev_conn: Conn, ents: dict[str, int]) -> None:
    dev_conn.execute(INSERT_TUPLE, ("document", ents["document"], "viewer", "user", ents["user"], None))
    # Remove the typed row first so the only remaining reference is the tuple's subject FK.
    dev_conn.execute("DELETE FROM public.users WHERE user_id = %s", (ents["user"],))
    with pytest.raises(errors.RestrictViolation, match="rt_subject_fk"):
        with dev_conn.transaction():
            dev_conn.execute("DELETE FROM public.entities WHERE entity_type = 'user' AND entity_id = %s",
                             (ents["user"],))
    with pytest.raises(errors.RestrictViolation, match="rt_object_fk"):
        with dev_conn.transaction():
            dev_conn.execute("DELETE FROM public.objects WHERE object_id = %s", (ents["document"],))
            dev_conn.execute("DELETE FROM public.entities WHERE entity_type = 'document' AND entity_id = %s",
                             (ents["document"],))


# --- relationship tuples: uniqueness and validity --------------------------------

def test_duplicate_active_tuple_null_subject_relation(dev_conn: Conn, ents: dict[str, int]) -> None:
    params = ("document", ents["document"], "viewer", "user", ents["user"], None)
    dev_conn.execute(INSERT_TUPLE, params)
    expect_error(dev_conn, errors.UniqueViolation, INSERT_TUPLE, params)  # NULLS NOT DISTINCT


def test_duplicate_active_tuple_with_subject_relation(dev_conn: Conn, ents: dict[str, int]) -> None:
    params = ("folder", ents["folder"], "viewer", "group", ents["group"], "member")
    dev_conn.execute(INSERT_TUPLE, params)
    expect_error(dev_conn, errors.UniqueViolation, INSERT_TUPLE, params)


def test_regrant_after_revocation_allowed(dev_conn: Conn, ents: dict[str, int]) -> None:
    rel = ("document", ents["document"], "viewer", "user", ents["user"], None)
    # Grant an hour ago, then revoke now (valid_to > valid_from), then grant again.
    tid = scalar(dev_conn, INSERT_TUPLE_TIMED + " RETURNING tuple_id",
                 (*rel, "2000-01-01T00:00:00Z", None))
    dev_conn.execute("UPDATE public.relationship_tuples SET valid_to = now() WHERE tuple_id = %s", (tid,))
    dev_conn.execute(INSERT_TUPLE, rel)
    versions = scalar(dev_conn, """
        SELECT count(*) FROM public.relationship_tuples
         WHERE object_type = %s AND object_id = %s AND relation = %s
           AND subject_type = %s AND subject_id = %s AND subject_relation IS NOT DISTINCT FROM %s
    """, rel)
    assert versions == 2  # history preserved alongside the new active copy


def test_two_revoked_copies_allowed(dev_conn: Conn, ents: dict[str, int]) -> None:
    rel = ("document", ents["document"], "editor", "user", ents["user"], None)
    dev_conn.execute(INSERT_TUPLE_TIMED, (*rel, "2000-01-01T00:00:00Z", "2000-02-01T00:00:00Z"))
    dev_conn.execute(INSERT_TUPLE_TIMED, (*rel, "2000-03-01T00:00:00Z", "2000-04-01T00:00:00Z"))


@pytest.mark.parametrize("valid_to", ["2000-01-01T00:00:00Z", "1999-12-31T00:00:00Z"])
def test_validity_interval_must_be_positive(dev_conn: Conn, ents: dict[str, int], valid_to: str) -> None:
    expect_error(dev_conn, errors.CheckViolation, INSERT_TUPLE_TIMED,
                 ("document", ents["document"], "viewer", "user", ents["user"], None,
                  "2000-01-01T00:00:00Z", valid_to))


def test_revoke_in_same_transaction_as_grant_violates_check(dev_conn: Conn, ents: dict[str, int]) -> None:
    """Documents a known consequence of now() being transaction-start time (see PROGRESS.md)."""
    tid = scalar(dev_conn, INSERT_TUPLE + " RETURNING tuple_id",
                 ("document", ents["document"], "viewer", "user", ents["user"], None))
    expect_error(dev_conn, errors.CheckViolation,
                 "UPDATE public.relationship_tuples SET valid_to = now() WHERE tuple_id = %s", (tid,))


# --- namespace tables -------------------------------------------------------------

def test_namespace_relation_type_restricted(dev_conn: Conn) -> None:
    expect_error(dev_conn, errors.CheckViolation,
                 "INSERT INTO public.namespace_relations (object_type, relation) VALUES ('widget', 'viewer')")


def test_namespace_relation_name_format(dev_conn: Conn) -> None:
    expect_error(dev_conn, errors.CheckViolation,
                 "INSERT INTO public.namespace_relations (object_type, relation) VALUES ('folder', 'Bad Name')")


@pytest.mark.parametrize(("params", "exc"), [
    (("folder", "admin", "this", None, None, None), errors.ForeignKeyViolation),              # unknown relation
    (("folder", "viewer", "computed_userset", "admin", None, None), errors.ForeignKeyViolation),  # unknown computed
    (("folder", "viewer", "tuple_to_userset", None, "admin", "viewer"), errors.ForeignKeyViolation),  # unknown tupleset
    (("folder", "viewer", "computed_userset", None, None, None), errors.CheckViolation),     # missing column
    (("folder", "viewer", "this", "owner", None, None), errors.CheckViolation),               # extra column
    (("folder", "viewer", "tuple_to_userset", None, "parent", None), errors.CheckViolation),  # missing ttu target
    (("folder", "viewer", "computed_userset", "viewer", None, None), errors.CheckViolation),  # self-reference
    (("folder", "viewer", "intersection", None, None, None), errors.CheckViolation),          # out of scope
    (("folder", "viewer", "this", None, None, None), errors.UniqueViolation),                 # duplicate rule
    (("folder", "viewer", "tuple_to_userset", None, "parent", "viewer"), errors.UniqueViolation),
])
def test_malformed_rewrite_rejected(dev_conn: Conn, params: tuple[Any, ...], exc: type[Exception]) -> None:
    expect_error(dev_conn, exc, INSERT_REWRITE, params)


def test_namespace_relations_match_spec(dev_conn: Conn) -> None:
    rows = set(dev_conn.execute("SELECT object_type, relation FROM public.namespace_relations").fetchall())
    expected = {("group", "member")} | {
        (t, r) for t in ("folder", "document") for r in ("owner", "editor", "viewer", "parent")
    }
    assert rows == expected


def test_namespace_rewrites_match_spec(dev_conn: Conn) -> None:
    rows = set(dev_conn.execute("""
        SELECT object_type, relation, rewrite_kind, computed_relation, tupleset_relation, ttu_relation
          FROM public.namespace_rewrites
    """).fetchall())
    expected = {("group", "member", "this", None, None, None)}
    for t in ("folder", "document"):
        expected |= {
            (t, "owner", "this", None, None, None),
            (t, "editor", "this", None, None, None),
            (t, "editor", "computed_userset", "owner", None, None),
            (t, "viewer", "this", None, None, None),
            (t, "viewer", "computed_userset", "editor", None, None),
            (t, "viewer", "tuple_to_userset", None, "parent", "viewer"),
            (t, "parent", "this", None, None, None),
        }
    assert rows == expected


def test_every_relation_has_a_rewrite(dev_conn: Conn) -> None:
    missing = dev_conn.execute("""
        SELECT r.object_type, r.relation
          FROM public.namespace_relations AS r
         WHERE NOT EXISTS (SELECT 1 FROM public.namespace_rewrites AS w
                            WHERE w.object_type = r.object_type AND w.relation = r.relation)
    """).fetchall()
    assert missing == []


# --- seed data ----------------------------------------------------------------------

def test_seed_entities_present(dev_conn: Conn, seed_ids: dict[tuple[str, str], int]) -> None:
    assert len(seed_ids) == 9
    for (entity_type, _), entity_id in seed_ids.items():
        assert scalar(dev_conn, "SELECT count(*) FROM public.entities WHERE entity_type = %s AND entity_id = %s",
                      (entity_type, entity_id)) == 1


def test_seed_tuples_present(dev_conn: Conn, seed_ids: dict[tuple[str, str], int]) -> None:
    from secureaccess.seed import SEED_TUPLES
    for t in SEED_TUPLES:
        n = scalar(dev_conn, """
            SELECT count(*) FROM public.relationship_tuples
             WHERE object_type = %s AND object_id = %s AND relation = %s
               AND subject_type = %s AND subject_id = %s
               AND subject_relation IS NOT DISTINCT FROM %s
               AND valid_to IS NULL
        """, (t.object_type, seed_ids[(t.object_type, t.object_name)], t.relation,
              t.subject_type, seed_ids[(t.subject_type, t.subject_name)], t.subject_relation))
        assert n == 1, t


def test_seed_is_idempotent(dev_conn: Conn, seed_ids: dict[tuple[str, str], int]) -> None:
    from secureaccess.seed import seed
    before = scalar(dev_conn, "SELECT count(*) FROM public.relationship_tuples")
    assert seed(dev_conn) == seed_ids
    assert scalar(dev_conn, "SELECT count(*) FROM public.relationship_tuples") == before


def test_no_orphan_entities(dev_conn: Conn) -> None:
    # Every entity has exactly one typed row of the matching type.
    orphans = dev_conn.execute("""
        SELECT e.entity_type, e.entity_id
          FROM public.entities AS e
          LEFT JOIN public.users   AS u ON e.entity_type = 'user'  AND u.user_id   = e.entity_id
          LEFT JOIN public.groups  AS g ON e.entity_type = 'group' AND g.group_id  = e.entity_id
          LEFT JOIN public.objects AS o ON e.entity_type IN ('folder', 'document')
                                       AND o.object_id = e.entity_id AND o.object_type = e.entity_type
         WHERE u.user_id IS NULL AND g.group_id IS NULL AND o.object_id IS NULL
    """).fetchall()
    assert orphans == []
