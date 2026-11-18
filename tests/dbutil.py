"""Test helpers for loading oracle-style graphs into the dev database.

Fixture graphs use small symbolic IDs (users 1-9, groups 10-19, ...). Loading
creates FRESH entities through the create_* helpers and maps each
(entity_type, fixture_id) to its real database ID, so test data never collides
with the seed or with other tests. Callers either roll the transaction back or
call `cleanup` afterwards.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace

import psycopg

from secureaccess.oracle import RelationTuple

IdMap = dict[tuple[str, int], int]

_CREATE = {
    "user": "SELECT public.create_user(%s)",
    "group": "SELECT public.create_group(%s)",
    "folder": "SELECT public.create_object('folder', %s)",
    "document": "SELECT public.create_object('document', %s)",
}


def create_entities(conn: psycopg.Connection, keys: Iterable[tuple[str, int]]) -> IdMap:
    ids: IdMap = {}
    for entity_type, fixture_id in sorted(set(keys)):
        row = conn.execute(_CREATE[entity_type], (f"test {entity_type} {fixture_id}",)).fetchone()
        assert row is not None
        ids[(entity_type, fixture_id)] = int(row[0])
    return ids


def entity_keys(tuples: Iterable[RelationTuple]) -> set[tuple[str, int]]:
    keys: set[tuple[str, int]] = set()
    for t in tuples:
        keys.add((t.object_type, t.object_id))
        keys.add((t.subject_type, t.subject_id))
    return keys


def map_tuple(t: RelationTuple, ids: IdMap) -> RelationTuple:
    return replace(t, object_id=ids[(t.object_type, t.object_id)], subject_id=ids[(t.subject_type, t.subject_id)])


def insert_tuples(conn: psycopg.Connection, tuples: Iterable[RelationTuple]) -> None:
    """Insert tuples verbatim, with their explicit validity intervals (test data loading only)."""
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO public.relationship_tuples
                (object_type, object_id, relation, subject_type, subject_id, subject_relation, valid_from, valid_to)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            [(t.object_type, t.object_id, t.relation, t.subject_type, t.subject_id, t.subject_relation,
              t.valid_from, t.valid_to) for t in tuples],
        )


def db_valid(tuples: Iterable[RelationTuple]) -> list[RelationTuple]:
    """Drop tuples the schema would reject: a second ACTIVE copy of the same tuple (rt_active_uq).

    Random generators may produce duplicates; overlapping *revoked* versions are legal.
    """
    seen: set[tuple[object, ...]] = set()
    kept: list[RelationTuple] = []
    for t in tuples:
        key = (t.object_type, t.object_id, t.relation, t.subject_type, t.subject_id, t.subject_relation)
        if t.valid_to is None:
            if key in seen:
                continue
            seen.add(key)
        kept.append(t)
    return kept


def load_graph(conn: psycopg.Connection, tuples: Iterable[RelationTuple],
               extra_entities: Iterable[tuple[str, int]] = ()) -> IdMap:
    """Create fresh entities for every fixture ID and insert the mapped tuples."""
    tuples = list(tuples)
    ids = create_entities(conn, entity_keys(tuples) | set(extra_entities))
    insert_tuples(conn, [map_tuple(t, ids) for t in tuples])
    return ids


def cleanup(conn: psycopg.Connection, ids: IdMap) -> None:
    """Remove test entities and every tuple touching them (test teardown only)."""
    db_ids = list(ids.values())
    if not db_ids:
        return
    with conn.transaction():
        conn.execute(
            "DELETE FROM rebac_closure.closure WHERE user_id = ANY(%s) OR object_id = ANY(%s)",
            (db_ids, db_ids),
        )
        # Strategy C: assignments involving the test entities, then their catalogue rows.
        conn.execute(
            """DELETE FROM rbac.role_permissions
                WHERE role_id IN (SELECT r.role_id FROM rbac.roles AS r WHERE r.source_id = ANY(%s))
                   OR permission_id IN (SELECT p.permission_id FROM rbac.permissions AS p WHERE p.object_id = ANY(%s))""",
            (db_ids, db_ids),
        )
        conn.execute(
            """DELETE FROM rbac.user_roles
                WHERE user_id = ANY(%s)
                   OR role_id IN (SELECT r.role_id FROM rbac.roles AS r WHERE r.source_id = ANY(%s))""",
            (db_ids, db_ids),
        )
        conn.execute("DELETE FROM rbac.permissions WHERE object_id = ANY(%s)", (db_ids,))
        conn.execute("DELETE FROM rbac.roles WHERE source_id = ANY(%s)", (db_ids,))
        conn.execute(
            "DELETE FROM public.relationship_tuples WHERE object_id = ANY(%s) OR subject_id = ANY(%s)",
            (db_ids, db_ids),
        )
        conn.execute("DELETE FROM public.users WHERE user_id = ANY(%s)", (db_ids,))
        conn.execute("DELETE FROM public.groups WHERE group_id = ANY(%s)", (db_ids,))
        conn.execute("DELETE FROM public.objects WHERE object_id = ANY(%s)", (db_ids,))
        conn.execute("DELETE FROM public.entities WHERE entity_id = ANY(%s)", (db_ids,))


def invert(ids: IdMap) -> dict[int, tuple[str, int]]:
    return {v: k for k, v in ids.items()}


def as_db(ids: IdMap, entity_type: str, values: Iterable[int]) -> frozenset[int]:
    return frozenset(ids[(entity_type, v)] for v in values)
