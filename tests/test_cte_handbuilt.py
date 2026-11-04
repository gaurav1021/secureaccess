"""Phase 3 gate (part 1): Strategy A agrees with the hand-built expectations AND
with the oracle on every (user, relation, object) triple of every hand-built
scenario, for current state and for historical points in time.

Each scenario is loaded with fresh entities inside a transaction that is rolled
back, so nothing persists.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime

import psycopg
import pytest

from dbutil import as_db, invert, load_graph, map_tuple
from fixtures.handbuilt import SCENARIOS, SPEC_NAMESPACE, TB, Scenario
from secureaccess.adapters import CteAdapter
from secureaccess.oracle import Oracle

pytestmark = pytest.mark.db

OUTSIDER = ("user", 999)  # a user with no tuples at all


@pytest.fixture
def loaded(dev_conn: psycopg.Connection, request: pytest.FixtureRequest) -> Iterator[tuple[CteAdapter, dict, Scenario]]:
    scenario: Scenario = request.param
    referenced = {("user", c.user) for c in scenario.checks} | {("user", l.user) for l in scenario.lookups}
    referenced |= {(c.object_type, c.object_id) for c in scenario.checks}
    referenced |= {(e.object_type, e.object_id) for e in scenario.expands}
    ids = load_graph(dev_conn, scenario.tuples, referenced | {OUTSIDER})
    yield CteAdapter(dev_conn), ids, scenario


def _probes(scenario: Scenario) -> list[datetime | None]:
    times = {t.valid_from for t in scenario.tuples} | {t.valid_to for t in scenario.tuples if t.valid_to}
    return [None, TB, *sorted(times)]


@pytest.mark.parametrize("loaded", SCENARIOS, ids=[s.name for s in SCENARIOS], indirect=True)
def test_handbuilt_expectations(loaded: tuple[CteAdapter, dict, Scenario]) -> None:
    cte, ids, scenario = loaded
    failures: list[str] = []
    for c in scenario.checks:
        uid, oid = ids[("user", c.user)], ids[(c.object_type, c.object_id)]
        got = (cte.check(uid, c.relation, c.object_type, oid) if c.at is None
               else cte.check_at(uid, c.relation, c.object_type, oid, c.at))
        if got is not c.expected:
            failures.append(f"check {c}: got {got}")
        if c.depth is not None:
            depth = cte.min_depth(uid, c.relation, c.object_type, oid, c.at)
            if depth != c.depth:
                failures.append(f"depth {c}: got {depth}")
    for e in scenario.expands:
        oid = ids[(e.object_type, e.object_id)]
        got = (cte.expand(e.relation, e.object_type, oid) if e.at is None
               else cte.expand_at(e.relation, e.object_type, oid, e.at))
        if got != as_db(ids, "user", e.expected):
            failures.append(f"expand {e}: got {got}")
    for l in scenario.lookups:
        uid = ids[("user", l.user)]
        got = (cte.lookup(uid, l.relation, l.object_type) if l.at is None
               else cte.lookup_at(uid, l.relation, l.object_type, l.at))
        if got != as_db(ids, l.object_type, l.expected):
            failures.append(f"lookup {l}: got {got}")
    assert failures == []


@pytest.mark.parametrize("loaded", SCENARIOS, ids=[s.name for s in SCENARIOS], indirect=True)
def test_full_oracle_agreement(loaded: tuple[CteAdapter, dict, Scenario]) -> None:
    """Every triple, every probe time: check, expand and lookup equal the oracle."""
    cte, ids, scenario = loaded
    oracle = Oracle(SPEC_NAMESPACE, [map_tuple(t, ids) for t in scenario.tuples])
    back = invert(ids)
    users = [db for (etype, _), db in ids.items() if etype == "user"]
    nodes = [(etype, db, rel) for (etype, _), db in ids.items()
             for (rtype, rel) in SPEC_NAMESPACE.relations if rtype == etype]
    failures: list[str] = []
    for at in _probes(scenario):
        for otype, oid, rel in nodes:
            want = oracle.expand(rel, otype, oid, at)
            got = cte.expand(rel, otype, oid) if at is None else cte.expand_at(rel, otype, oid, at)
            if got != want:
                failures.append(f"expand {back[oid]}#{rel} at {at}: cte={got} oracle={want}")
            for u in users:
                want_c = u in want
                got_c = cte.check(u, rel, otype, oid) if at is None else cte.check_at(u, rel, otype, oid, at)
                if got_c != want_c:
                    failures.append(f"check {back[u]} {back[oid]}#{rel} at {at}: cte={got_c} oracle={want_c}")
        for u in users:
            for (rtype, rel) in SPEC_NAMESPACE.relations:
                want_l = oracle.lookup(u, rel, rtype, at)
                got_l = cte.lookup(u, rel, rtype) if at is None else cte.lookup_at(u, rel, rtype, at)
                if got_l != want_l:
                    failures.append(f"lookup {back[u]} {rtype}#{rel} at {at}: cte={got_l} oracle={want_l}")
    assert failures == []
