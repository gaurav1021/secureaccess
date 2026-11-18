"""Phase 6: benchmark workloads (secureaccess/workload.py), the oracle's
expand_with_depth, and the harness's recording of errors as results.
"""

from __future__ import annotations

import random
from collections import Counter
from datetime import UTC, datetime

import psycopg
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from fixtures.handbuilt import SPEC_NAMESPACE
from secureaccess.adapters import CteAdapter
from secureaccess.benchmark import _blocks, rotated, timed
from secureaccess.generator import SHAPES, generate
from secureaccess.oracle import Oracle, RelationTuple
from secureaccess.workload import WRITE_TYPES, build_checks, build_writes
from test_oracle_fixpoint import FOLDERS, GROUPS, USERS, DOCS, relation_tuple


def oracle_for(graph) -> Oracle:  # type: ignore[no-untyped-def]
    return Oracle(SPEC_NAMESPACE, [RelationTuple(*t, valid_from=datetime(2000, 1, 1, tzinfo=UTC)) for t in graph.tuples])


@settings(max_examples=150, deadline=None)
@given(st.lists(relation_tuple(), max_size=25))
def test_expand_with_depth_equals_min_depth(tuples: list[RelationTuple]) -> None:
    oracle = Oracle(SPEC_NAMESPACE, tuples)
    for (otype, rel) in SPEC_NAMESPACE.relations:
        for oid in {"group": GROUPS, "folder": FOLDERS, "document": DOCS}[otype]:
            got = oracle.expand_with_depth(rel, otype, oid)
            assert set(got) == oracle.expand(rel, otype, oid)
            assert got == {u: oracle.min_depth(u, rel, otype, oid) for u in got}
            assert all(oracle.min_depth(u, rel, otype, oid) is None for u in USERS if u not in got)


@pytest.mark.parametrize("shape", list(SHAPES))
def test_checks_are_half_allow_correct_and_cover_depths(shape: str) -> None:
    g = generate(shape, "S")
    oracle = oracle_for(g)
    checks = build_checks(g, oracle, 600, random.Random(3))
    assert len(checks) == 600 and sum(c.expected for c in checks) == 300
    for c in checks[:150]:
        assert oracle.min_depth(c.user_id, c.relation, c.object_type, c.object_id) == c.depth
    depths = Counter(c.depth for c in checks if c.expected)
    assert len(depths) >= 3 and max(depths.values()) - min(depths.values()) <= 1   # round-robin over depths
    assert checks == build_checks(g, oracle, 600, random.Random(3))                # deterministic


def test_write_pairs_restore_state() -> None:
    g = generate("diamond_heavy", "S")
    writes = build_writes(g, 10, random.Random(5))
    assert Counter(w.kind for w in writes) == dict.fromkeys(WRITE_TYPES, 10)
    model = set(g.tuples)
    for w in writes:
        for m in (w.do, w.undo):
            if m.method == "grant":
                assert m.args not in model
                model.add(m.args)                                    # type: ignore[arg-type]
            elif m.method == "revoke":
                assert m.args in model
                model.discard(m.args)                                # type: ignore[arg-type]
            elif m.method in ("add_member", "remove_member"):
                t = ("group", m.args[0], "member", m.args[1], m.args[2], m.args[3])
                assert (t in model) == (m.method == "remove_member")
                model.add(t) if m.method == "add_member" else model.discard(t)
            else:                                                    # move: replace the single parent
                otype, oid, new = m.args
                old = [t for t in model if t[:3] == (otype, oid, "parent")]
                assert len(old) == 1
                model.discard(old[0])
                model.add((otype, oid, "parent", "folder", new, None))
        assert model == set(g.tuples), w                             # every pair restores the state


def test_harness_helpers() -> None:
    assert rotated(["a", "b", "c"], 4) == ["b", "c", "a"]
    assert _blocks(5, 2) == [range(0, 2), range(2, 4), range(4, 5)]


@pytest.mark.db
def test_timed_records_errors_as_results(dev_conn: psycopg.Connection, seed_ids: dict) -> None:
    user, doc = seed_ids[("user", "Gaurav")], seed_ids[("document", "Document 101")]
    cte = CteAdapter(dev_conn)
    assert timed(cte.check, user, "viewer", "document", doc).status == "ok"
    dev_conn.execute("SET rebac_cte.max_depth = 1")              # Gaurav reaches Document 101 at depth 2
    assert timed(cte.check, user, "viewer", "document", doc).status == "depth_limit"
    dev_conn.rollback()
    dev_conn.execute("SET statement_timeout = '10ms'")
    out = timed(lambda: dev_conn.execute("SELECT pg_sleep(1)"))
    assert out.status == "timeout" and out.latency_ns > 0
    dev_conn.rollback()
    out = timed(cte.check, user, "member", "document", doc)
    assert out.status == "error" and "ValueError" in out.error
