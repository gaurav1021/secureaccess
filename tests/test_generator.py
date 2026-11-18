"""Phase 6: the synthetic graph generator (secureaccess/generator.py).

Pure tests: determinism, size near the target tuple count, namespace and type
validity of every tuple, and the structural properties each shape promises.
Database test: a generated graph loads with COPY into a rolled-back dev
transaction and every strategy agrees with the oracle on its check workload.
"""

from __future__ import annotations

import random
from collections import defaultdict
from datetime import UTC, datetime

import psycopg
import pytest

from fixtures.handbuilt import SPEC_NAMESPACE
from secureaccess.adapters import ClosureAdapter, CteAdapter, RbacAdapter
from secureaccess.generator import SCALES, SHAPES, generate, load_graph
from secureaccess.oracle import Oracle, RelationTuple
from secureaccess.workload import build_checks


def oracle_for(graph) -> Oracle:  # type: ignore[no-untyped-def]
    return Oracle(SPEC_NAMESPACE, [RelationTuple(*t, valid_from=datetime(2000, 1, 1, tzinfo=UTC)) for t in graph.tuples])


@pytest.mark.parametrize("shape", list(SHAPES))
def test_deterministic_per_seed(shape: str) -> None:
    assert generate(shape, "S", 7).tuples == generate(shape, "S", 7).tuples
    assert generate(shape, "S", 7).tuples != generate(shape, "S", 8).tuples


@pytest.mark.parametrize("scale", ["S", "M"])
@pytest.mark.parametrize("shape", list(SHAPES))
def test_size_and_validity(shape: str, scale: str) -> None:
    g = generate(shape, scale)
    assert abs(len(g.tuples) - SCALES[scale]) <= 0.1 * SCALES[scale]
    assert len(set(g.tuples)) == len(g.tuples)                         # no duplicate active tuples
    types = {**dict.fromkeys(g.users, "user"), **dict.fromkeys(g.groups, "group"),
             **dict.fromkeys(g.folders, "folder"), **dict.fromkeys(g.documents, "document")}
    assert len(types) == len(g.users) + len(g.groups) + len(g.folders) + len(g.documents)   # IDs unique across types
    for otype, oid, rel, stype, sid, srel in g.tuples:
        assert types[oid] == otype and types[sid] == stype
        assert SPEC_NAMESPACE.defines(otype, rel)
        assert srel is None or SPEC_NAMESPACE.defines(stype, srel)
        assert (rel == "parent") == (stype == "folder" and srel is None)   # parents are bare folders only


def _has_cycle(edges: dict[int, set[int]]) -> bool:
    state: dict[int, int] = {}

    def visit(n: int) -> bool:
        state[n] = 1
        for m in edges.get(n, ()):
            if state.get(m) == 1 or (m not in state and visit(m)):
                return True
        state[n] = 2
        return False

    return any(n not in state and visit(n) for n in list(edges))


def test_shape_structure() -> None:
    for shape_name, shape in SHAPES.items():
        g = generate(shape_name, "M")
        nest: dict[int, set[int]] = defaultdict(set)
        doc_parents: dict[int, int] = defaultdict(int)
        for otype, oid, rel, stype, sid, _ in g.tuples:
            if otype == "group" and stype == "group":
                nest[oid].add(sid)
            if otype == "document" and rel == "parent":
                doc_parents[oid] += 1
        assert len(g.folder_levels) == shape.folder_depth and len(g.group_levels) == shape.group_depth
        assert _has_cycle(nest) == (shape.cycle_rate > 0), shape_name
        multi = sum(1 for n in doc_parents.values() if n > 1) / len(g.documents)
        assert abs(multi - shape.multi_path_rate) < 0.05, (shape_name, multi)


def test_deep_narrow_is_deeper_than_shallow_wide() -> None:
    def max_depth(shape: str) -> int:
        g = generate(shape, "S")
        o = oracle_for(g)
        return max(max(o.expand_with_depth("viewer", "document", d).values(), default=0) for d in g.documents)

    assert max_depth("deep_narrow") > max_depth("shallow_wide") + 4
    assert max_depth("deep_narrow") <= 32            # within Strategy A's default depth limit


@pytest.mark.db
@pytest.mark.parametrize("shape", list(SHAPES))
def test_loaded_graph_agrees_with_oracle(dev_conn: psycopg.Connection, shape: str) -> None:
    """COPY a generated S graph into dev (IDs offset past existing data, rolled back), build the
    derived state, and compare every strategy with the oracle on a check workload."""
    offset = int(dev_conn.execute("SELECT max(entity_id) FROM public.entities").fetchone()[0]) + 1_000_000  # type: ignore[index]
    g = generate(shape, "S", id_offset=offset)
    load_graph(dev_conn, g, advance_sequence=False)
    closure, rbac = ClosureAdapter(dev_conn), RbacAdapter(dev_conn)
    closure.rebuild()
    rbac.rebuild()
    checks = build_checks(g, oracle_for(g), 200, random.Random(1))
    for adapter in (CteAdapter(dev_conn), closure, rbac):
        wrong = [c for c in checks if adapter.check(c.user_id, c.relation, c.object_type, c.object_id) != c.expected]
        assert wrong == [], (adapter.name, wrong[:3])
