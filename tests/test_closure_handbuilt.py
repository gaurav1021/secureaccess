"""Phase 4 gate (part 2): Strategy B on the hand-built scenarios (current state).

Two ways of building the closure, both inside rolled-back transactions:
  * full: load every tuple version verbatim, then rebac_closure.rebuild();
  * incremental: grant the scenario's ACTIVE tuples one by one through
    rebac_closure.grant_tuple, then assert diff() is empty (incremental == rebuild).
Either way, every current-state hand-built expectation must hold, and check /
expand / lookup must agree with the oracle on every triple.
"""

from __future__ import annotations

import psycopg
import pytest

from dbutil import as_db, create_entities, entity_keys, invert, load_graph, map_tuple
from fixtures.handbuilt import SCENARIOS, SPEC_NAMESPACE, Scenario
from secureaccess.adapters import ClosureAdapter
from secureaccess.oracle import Oracle

pytestmark = pytest.mark.db

OUTSIDER = ("user", 999)


def referenced(scenario: Scenario) -> set[tuple[str, int]]:
    keys = {("user", c.user) for c in scenario.checks} | {("user", l.user) for l in scenario.lookups}
    keys |= {(c.object_type, c.object_id) for c in scenario.checks}
    keys |= {(e.object_type, e.object_id) for e in scenario.expands}
    return keys | {OUTSIDER}


def verify(closure: ClosureAdapter, ids: dict, scenario: Scenario) -> list[str]:
    failures: list[str] = []
    for c in scenario.checks:
        if c.at is None:
            got = closure.check(ids[("user", c.user)], c.relation, c.object_type, ids[(c.object_type, c.object_id)])
            if got is not c.expected:
                failures.append(f"check {c}: got {got}")
    for e in scenario.expands:
        if e.at is None and closure.expand(e.relation, e.object_type, ids[(e.object_type, e.object_id)]) \
                != as_db(ids, "user", e.expected):
            failures.append(f"expand {e}")
    for l in scenario.lookups:
        if l.at is None and closure.lookup(ids[("user", l.user)], l.relation, l.object_type) \
                != as_db(ids, l.object_type, l.expected):
            failures.append(f"lookup {l}")
    # Full agreement with the oracle on every triple (current state).
    oracle = Oracle(SPEC_NAMESPACE, [map_tuple(t, ids) for t in scenario.tuples])
    back = invert(ids)
    users = [db for (etype, _), db in ids.items() if etype == "user"]
    for (etype, _), oid in ids.items():
        for (rtype, rel) in SPEC_NAMESPACE.relations:
            if rtype != etype:
                continue
            want = oracle.expand(rel, etype, oid)
            if closure.expand(rel, etype, oid) != want:
                failures.append(f"oracle expand {back[oid]}#{rel}")
            for u in users:
                if closure.check(u, rel, etype, oid) != (u in want):
                    failures.append(f"oracle check {back[u]} {back[oid]}#{rel}")
    for u in users:
        for (rtype, rel) in SPEC_NAMESPACE.relations:
            if closure.lookup(u, rel, rtype) != oracle.lookup(u, rel, rtype):
                failures.append(f"oracle lookup {back[u]} {rtype}#{rel}")
    return failures


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s.name for s in SCENARIOS])
def test_full_rebuild(dev_conn: psycopg.Connection, scenario: Scenario) -> None:
    ids = load_graph(dev_conn, scenario.tuples, referenced(scenario))
    closure = ClosureAdapter(dev_conn)
    closure.rebuild()
    assert verify(closure, ids, scenario) == []


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s.name for s in SCENARIOS])
def test_incremental_grants_equal_rebuild(dev_conn: psycopg.Connection, scenario: Scenario) -> None:
    ids = create_entities(dev_conn, entity_keys(scenario.tuples) | referenced(scenario))
    closure = ClosureAdapter(dev_conn)
    for t in scenario.tuples:
        if t.valid_to is None:
            m = map_tuple(t, ids)
            closure.grant(m.object_type, m.object_id, m.relation, m.subject_type, m.subject_id, m.subject_relation)
    assert closure.diff() == []
    assert verify(closure, ids, scenario) == []
