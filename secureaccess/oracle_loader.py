"""Load the oracle's inputs (namespace + tuples) from a project database.

Purpose: the only bridge between the database and the pure-Python oracle. It
reads rows; it never evaluates permissions.

Known limitations:
- Loads ALL tuple versions into memory (needed for historical checks); fine
  for test-sized graphs, not intended for XL benchmark graphs.
"""

from __future__ import annotations

import psycopg

from secureaccess.oracle import Namespace, Oracle, RelationTuple


def load_namespace(conn: psycopg.Connection) -> Namespace:
    relations = conn.execute(
        "SELECT object_type, relation FROM public.namespace_relations"
    ).fetchall()
    rewrites = conn.execute(
        """
        SELECT object_type, relation, rewrite_kind, computed_relation, tupleset_relation, ttu_relation
          FROM public.namespace_rewrites
        """
    ).fetchall()
    return Namespace.from_rows(relations, rewrites)


def load_tuples(conn: psycopg.Connection) -> list[RelationTuple]:
    # Every version, active and revoked, so historical checks can be evaluated.
    rows = conn.execute(
        """
        SELECT object_type, object_id, relation, subject_type, subject_id, subject_relation,
               valid_from, valid_to
          FROM public.relationship_tuples
         ORDER BY tuple_id
        """
    ).fetchall()
    return [RelationTuple(*row) for row in rows]


def load_oracle(conn: psycopg.Connection) -> Oracle:
    return Oracle(load_namespace(conn), load_tuples(conn))
