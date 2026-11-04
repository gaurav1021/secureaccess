"""Strategy A depth-limit semantics (documented in sql/rebac_cte/020_api.sql).

With limit L and the oracle's unbounded min_depth d:
  * d <= L                  -> check returns TRUE
  * user unreachable at all -> check returns FALSE or raises DepthLimitExceeded
  * d > L                   -> check MUST raise (never a silent FALSE)
  * expand / lookup either raise or return exactly the oracle's answer.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import TypeVar

import psycopg
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from dbutil import db_valid, load_graph, map_tuple
from fixtures.handbuilt import NESTED_FOLDERS, SCENARIOS, SPEC_NAMESPACE, TB
from secureaccess.adapters import CteAdapter, DepthLimitExceeded
from secureaccess.db import connect
from secureaccess.oracle import Oracle, RelationTuple
from test_oracle_fixpoint import relation_tuple

pytestmark = pytest.mark.db

T = TypeVar("T")
LIMIT = "LIMIT"


def attempt(conn: psycopg.Connection, fn: Callable[[], T]) -> T | str:
    """Run fn inside a savepoint; return LIMIT if it raised DepthLimitExceeded."""
    try:
        with conn.transaction():
            return fn()
    except DepthLimitExceeded:
        return LIMIT


def set_limit(conn: psycopg.Connection, k: int) -> None:
    conn.execute("SELECT set_config('rebac_cte.max_depth', %s, true)", (str(k),))


def verify_limit_semantics(conn: psycopg.Connection, tuples: list[RelationTuple], k: int,
                           probes: list[datetime | None]) -> dict[str, int]:
    """Load the graph, apply limit k, check every triple against the rule. Returns outcome counts."""
    ids = load_graph(conn, tuples, {("user", 999)})
    set_limit(conn, k)
    cte = CteAdapter(conn)
    oracle = Oracle(SPEC_NAMESPACE, [map_tuple(t, ids) for t in tuples])
    users = [db for (etype, _), db in ids.items() if etype == "user"]
    nodes = [(etype, db, rel) for (etype, _), db in ids.items()
             for (rtype, rel) in SPEC_NAMESPACE.relations if rtype == etype]
    counts = {"allow": 0, "deny": 0, "limit": 0}
    for at in probes:
        for otype, oid, rel in nodes:
            for u in users:
                d = oracle.min_depth(u, rel, otype, oid, at)
                got = attempt(conn, lambda: cte.check(u, rel, otype, oid) if at is None
                              else cte.check_at(u, rel, otype, oid, at))
                where = (u, otype, oid, rel, at, k, d)
                if d is not None and d <= k:
                    assert got is True, where
                elif d is None:
                    assert got in (False, LIMIT), where
                else:
                    assert got == LIMIT, where   # reachable beyond the limit: must not be a silent FALSE
                counts["allow" if got is True else "deny" if got is False else "limit"] += 1
            got_e = attempt(conn, lambda: cte.expand(rel, otype, oid) if at is None
                            else cte.expand_at(rel, otype, oid, at))
            assert got_e == LIMIT or got_e == oracle.expand(rel, otype, oid, at), (otype, oid, rel, at, k)
        for u in users:
            for (rtype, rel) in SPEC_NAMESPACE.relations:
                got_l = attempt(conn, lambda: cte.lookup(u, rel, rtype) if at is None
                                else cte.lookup_at(u, rel, rtype, at))
                assert got_l == LIMIT or got_l == oracle.lookup(u, rel, rtype, at), (u, rtype, rel, at, k)
    return counts


@pytest.mark.parametrize("k", [1, 2, 3, 4, 5])
def test_limit_semantics_on_handbuilt_scenarios(dev_conn: psycopg.Connection, k: int) -> None:
    totals = {"allow": 0, "deny": 0, "limit": 0}
    for scenario in SCENARIOS:
        with dev_conn.transaction(force_rollback=True):
            counts = verify_limit_semantics(dev_conn, list(scenario.tuples), k, [None, TB])
        for key in totals:
            totals[key] += counts[key]
    assert totals["allow"] > 0 and totals["deny"] > 0
    if k <= 3:
        assert totals["limit"] > 0, "small limits must actually truncate some hand-built searches"


def test_exact_boundary_on_folder_chain(dev_conn: psycopg.Connection) -> None:
    """user1 reaches document 40 at depth exactly 4 in NESTED_FOLDERS."""
    ids = load_graph(dev_conn, NESTED_FOLDERS.tuples)
    cte = CteAdapter(dev_conn)
    u, doc = ids[("user", 1)], ids[("document", 40)]
    set_limit(dev_conn, 4)
    assert cte.check(u, "viewer", "document", doc) is True
    set_limit(dev_conn, 3)
    assert attempt(dev_conn, lambda: cte.check(u, "viewer", "document", doc)) == LIMIT
    set_limit(dev_conn, 32)
    assert cte.check(u, "viewer", "document", doc) is True


def test_invalid_limit_rejected(dev_conn: psycopg.Connection, seed_ids: dict) -> None:
    set_limit(dev_conn, 0)
    with pytest.raises(ValueError):
        with dev_conn.transaction():
            CteAdapter(dev_conn).check(seed_ids[("user", "Gaurav")], "viewer", "document",
                                       seed_ids[("document", "Document 101")])


def test_default_limit_is_32(dev_conn: psycopg.Connection) -> None:
    row = dev_conn.execute("SELECT rebac_cte.max_depth()").fetchone()
    assert row == (32,)


@settings(max_examples=60, deadline=None)
@given(st.lists(relation_tuple(), min_size=1, max_size=20), st.integers(1, 3))
def test_limit_semantics_on_random_graphs(tuples: list[RelationTuple], k: int) -> None:
    with connect("dev") as conn:
        with conn.transaction(force_rollback=True):
            verify_limit_semantics(conn, db_valid(tuples), k, [None])
