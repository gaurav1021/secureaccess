"""Seed data: the user's prototype sample graph, ported with BIGINT IDs.

Purpose: load the Gaurav/Rahul/Priya sample graph into `secureaccess_dev`.
Entities are created through the `create_*` SQL helpers (global ID sequence);
tuples reference entities only by ID - names are resolved to IDs here, at
load time, and never stored in tuples.

Graph (edges chosen for this project; CLAUDE.md names the entities but not the edges):
    group:engineering#member @ user:Gaurav
    group:engineering#member @ user:Rahul
    group:hr#member          @ user:Priya
    folder:Project Alpha#viewer @ group:engineering#member
    folder:Project Alpha#owner  @ user:Gaurav
    folder:Project Beta#viewer  @ group:hr#member
    document:Document 101#parent @ folder:Project Alpha
    document:Document 102#parent @ folder:Project Beta
Expected on Document 101 (viewer): Gaurav ALLOW (2 paths), Rahul ALLOW, Priya DENY.

Idempotent: entities are looked up by (type, display_name) before creation,
and a tuple is inserted only if no identical active tuple exists.

Known limitations:
- Display names are not unique in the schema; seeding fails loudly if a seed
  name is ambiguous within its type.
- Seed tuples get valid_from = now() of the seeding transaction.
"""

from __future__ import annotations

from dataclasses import dataclass

import psycopg

# (entity_type, display_name)
SEED_ENTITIES: tuple[tuple[str, str], ...] = (
    ("user", "Gaurav"),
    ("user", "Rahul"),
    ("user", "Priya"),
    ("group", "engineering"),
    ("group", "hr"),
    ("folder", "Project Alpha"),
    ("folder", "Project Beta"),
    ("document", "Document 101"),
    ("document", "Document 102"),
)


@dataclass(frozen=True)
class SeedTuple:
    object_type: str
    object_name: str
    relation: str
    subject_type: str
    subject_name: str
    subject_relation: str | None = None


SEED_TUPLES: tuple[SeedTuple, ...] = (
    SeedTuple("group", "engineering", "member", "user", "Gaurav"),
    SeedTuple("group", "engineering", "member", "user", "Rahul"),
    SeedTuple("group", "hr", "member", "user", "Priya"),
    SeedTuple("folder", "Project Alpha", "viewer", "group", "engineering", "member"),
    SeedTuple("folder", "Project Alpha", "owner", "user", "Gaurav"),
    SeedTuple("folder", "Project Beta", "viewer", "group", "hr", "member"),
    SeedTuple("document", "Document 101", "parent", "folder", "Project Alpha"),
    SeedTuple("document", "Document 102", "parent", "folder", "Project Beta"),
)

# Lookup-by-display-name query per entity type (parameter: display_name).
_LOOKUP_SQL: dict[str, str] = {
    "user": "SELECT user_id FROM public.users WHERE display_name = %s",
    "group": "SELECT group_id FROM public.groups WHERE display_name = %s",
    "folder": "SELECT object_id FROM public.objects WHERE object_type = 'folder' AND display_name = %s",
    "document": "SELECT object_id FROM public.objects WHERE object_type = 'document' AND display_name = %s",
}


def find_entity(conn: psycopg.Connection, entity_type: str, name: str) -> int | None:
    """Return the ID of the entity with this type and display name, or None."""
    rows = conn.execute(_LOOKUP_SQL[entity_type], (name,)).fetchall()
    if len(rows) > 1:
        raise RuntimeError(f"seed name {entity_type}:{name!r} is ambiguous ({len(rows)} rows)")
    return int(rows[0][0]) if rows else None


def _create_entity(conn: psycopg.Connection, entity_type: str, name: str) -> int:
    if entity_type == "user":
        row = conn.execute("SELECT public.create_user(%s)", (name,)).fetchone()
    elif entity_type == "group":
        row = conn.execute("SELECT public.create_group(%s)", (name,)).fetchone()
    else:
        row = conn.execute("SELECT public.create_object(%s, %s)", (entity_type, name)).fetchone()
    assert row is not None
    return int(row[0])


def _insert_tuple_if_absent(conn: psycopg.Connection, t: SeedTuple, ids: dict[tuple[str, str], int]) -> bool:
    """Insert the tuple unless an identical active tuple exists. Returns True if inserted."""
    params = (
        t.object_type,
        ids[(t.object_type, t.object_name)],
        t.relation,
        t.subject_type,
        ids[(t.subject_type, t.subject_name)],
        t.subject_relation,
    )
    # ON CONFLICT targets the partial unique index rt_active_uq (active tuples only).
    cur = conn.execute(
        """
        INSERT INTO public.relationship_tuples
            (object_type, object_id, relation, subject_type, subject_id, subject_relation)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (object_type, object_id, relation, subject_type, subject_id, subject_relation)
            WHERE valid_to IS NULL
        DO NOTHING
        """,
        params,
    )
    return cur.rowcount == 1


def seed(conn: psycopg.Connection) -> dict[tuple[str, str], int]:
    """Load the seed graph in one transaction. Returns {(type, name): id}.

    Tuples are bulk-inserted directly, so the derived stores of Strategies B
    (closure) and C (RBAC assignments) are then reconciled with their
    rebuild() functions. Both apply only the difference, so this is cheap on
    the seed-sized dev database and a no-op when nothing changed.
    """
    ids: dict[tuple[str, str], int] = {}
    with conn.transaction():
        for entity_type, name in SEED_ENTITIES:
            existing = find_entity(conn, entity_type, name)
            ids[(entity_type, name)] = existing if existing is not None else _create_entity(conn, entity_type, name)
        for t in SEED_TUPLES:
            _insert_tuple_if_absent(conn, t, ids)
        if _installed(conn, "rebac_closure.rebuild(integer)"):
            conn.execute("SELECT * FROM rebac_closure.rebuild()")
        if _installed(conn, "rbac.rebuild()"):
            conn.execute("SELECT * FROM rbac.rebuild()")
    return ids


def _installed(conn: psycopg.Connection, signature: str) -> bool:
    row = conn.execute("SELECT to_regprocedure(%s) IS NOT NULL", (signature,)).fetchone()
    return bool(row and row[0])
