"""Phase 5 gate (part 1): Strategy C (RBAC) on the hand-built scenarios (current state).

Two ways of building the RBAC assignments, both inside rolled-back transactions:
  * full: load every tuple version verbatim, then rbac.rebuild() maps the graph;
  * incremental: grant the scenario's ACTIVE tuples one by one through
    rbac.grant_tuple, then assert diff() is empty (incremental == full mapping).
Either way, every current-state hand-built expectation must hold, and check /
expand / lookup must agree with the oracle on every triple (tests/scenario_check.py).
"""

from __future__ import annotations

import psycopg
import pytest

from dbutil import create_entities, entity_keys, load_graph, map_tuple
from fixtures.handbuilt import SCENARIOS, Scenario
from scenario_check import referenced, verify
from secureaccess.adapters import RbacAdapter

pytestmark = pytest.mark.db


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s.name for s in SCENARIOS])
def test_full_rebuild(dev_conn: psycopg.Connection, scenario: Scenario) -> None:
    ids = load_graph(dev_conn, scenario.tuples, referenced(scenario))
    rbac = RbacAdapter(dev_conn)
    rbac.rebuild()
    assert rbac.diff() == []
    assert verify(rbac, ids, scenario) == []


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s.name for s in SCENARIOS])
def test_incremental_grants_equal_rebuild(dev_conn: psycopg.Connection, scenario: Scenario) -> None:
    ids = create_entities(dev_conn, entity_keys(scenario.tuples) | referenced(scenario))
    rbac = RbacAdapter(dev_conn)
    for t in scenario.tuples:
        if t.valid_to is None:
            m = map_tuple(t, ids)
            rbac.grant(m.object_type, m.object_id, m.relation, m.subject_type, m.subject_id, m.subject_relation)
    assert rbac.diff() == []
    assert verify(rbac, ids, scenario) == []
