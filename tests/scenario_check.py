"""Strategy-agnostic verification of an adapter against a hand-built scenario
(current state only): the scenario's hand-written expectations, plus full
agreement with the oracle on every (user, relation, object) triple.
Used by the scenario tests of the strategies that hold current state only
(rebac_closure, rbac).
"""

from __future__ import annotations

from dbutil import as_db, invert, map_tuple
from fixtures.handbuilt import SPEC_NAMESPACE, Scenario
from secureaccess.adapters import Authorizer
from secureaccess.oracle import Oracle

OUTSIDER = ("user", 999)


def referenced(scenario: Scenario) -> set[tuple[str, int]]:
    keys = {("user", c.user) for c in scenario.checks} | {("user", l.user) for l in scenario.lookups}
    keys |= {(c.object_type, c.object_id) for c in scenario.checks}
    keys |= {(e.object_type, e.object_id) for e in scenario.expands}
    return keys | {OUTSIDER}


def verify(adapter: Authorizer, ids: dict, scenario: Scenario) -> list[str]:
    failures: list[str] = []
    for c in scenario.checks:
        if c.at is None:
            got = adapter.check(ids[("user", c.user)], c.relation, c.object_type, ids[(c.object_type, c.object_id)])
            if got is not c.expected:
                failures.append(f"check {c}: got {got}")
    for e in scenario.expands:
        if e.at is None and adapter.expand(e.relation, e.object_type, ids[(e.object_type, e.object_id)]) \
                != as_db(ids, "user", e.expected):
            failures.append(f"expand {e}")
    for l in scenario.lookups:
        if l.at is None and adapter.lookup(ids[("user", l.user)], l.relation, l.object_type) \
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
            if adapter.expand(rel, etype, oid) != want:
                failures.append(f"oracle expand {back[oid]}#{rel}")
            for u in users:
                if adapter.check(u, rel, etype, oid) != (u in want):
                    failures.append(f"oracle check {back[u]} {back[oid]}#{rel}")
    for u in users:
        for (rtype, rel) in SPEC_NAMESPACE.relations:
            if adapter.lookup(u, rel, rtype) != oracle.lookup(u, rel, rtype):
                failures.append(f"oracle lookup {back[u]} {rtype}#{rel}")
    return failures
