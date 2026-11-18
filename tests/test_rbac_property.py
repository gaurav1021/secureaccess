"""Phase 5 gate (part 2): property-based testing of Strategy C (RBAC) under random
mutation sequences, including cycles (nested-group cycles via add_member,
folder-parent cycles via grant/move), diamonds and the FK-valid odd tuple shapes
of the oracle tests (user as parent, bare folder/group subjects, folder#viewer
as a parent subject).

After EVERY committed mutation (see tests/modeltest.py):
  * DB active tuples == independent model; reported tuple counts == model;
  * incremental RBAC state == the full mapping: rbac.diff() is empty;
  * the reported assignment counts equal the observed change of user_roles +
    role_permissions (exactly for single-tuple mutations; net for move);
  * Strategy C agrees with the oracle: expand on every node, sampled check and lookup.

Example count: SECUREACCESS_PROPERTY_EXAMPLES (default 40).
"""

from __future__ import annotations

import os
import random

import psycopg
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from dbutil import cleanup, create_entities
from modeltest import KEYS, Harness, assert_current_state, op
from secureaccess.adapters import RbacAdapter
from secureaccess.db import connect
from test_oracle_fixpoint import shape

pytestmark = pytest.mark.db

EXAMPLES = int(os.environ.get("SECUREACCESS_PROPERTY_EXAMPLES", "40"))


def assignment_rows(conn: psycopg.Connection, db_ids: list[int]) -> set[tuple[object, ...]]:
    """user_roles and role_permissions rows touching the test entities (all of them change
    only through the test's mutations; every assignment involves a test user or object)."""
    ur = conn.execute("SELECT 'ur', user_id, role_id FROM rbac.user_roles WHERE user_id = ANY(%s)", (db_ids,)).fetchall()
    rp = conn.execute(
        """SELECT 'rp', rp.role_id, rp.permission_id
             FROM rbac.role_permissions rp JOIN rbac.permissions p ON p.permission_id = rp.permission_id
            WHERE p.object_id = ANY(%s)""", (db_ids,)).fetchall()
    return set(ur) | set(rp)


@settings(max_examples=EXAMPLES, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(initial=st.lists(shape, max_size=10), ops=st.lists(op, min_size=1, max_size=12), rnd=st.randoms(use_true_random=False))
def test_rbac_agrees_with_oracle_and_mapping_under_random_mutations(
        initial: list, ops: list, rnd: random.Random) -> None:  # type: ignore[type-arg]
    with connect("dev", autocommit=True) as conn:
        ids = create_entities(conn, KEYS)
        db_ids = list(ids.values())
        try:
            rbac = RbacAdapter(conn)
            h = Harness(rbac, ids)
            for step, operation in enumerate([("grant", s) for s in initial] + ops):
                before = assignment_rows(conn, db_ids)
                if not h.apply(operation):
                    continue
                after = assignment_rows(conn, db_ids)
                res = h.last
                assert res is not None and res.derived_inserted is not None and res.derived_deleted is not None
                if operation[0] == "move":
                    assert res.derived_inserted - res.derived_deleted == len(after) - len(before), (step, operation, res)
                else:
                    assert res.derived_inserted == len(after - before), (step, operation, res)
                    assert res.derived_deleted == len(before - after), (step, operation, res)
                assert rbac.diff() == [], (step, operation)              # incremental == full mapping
                assert_current_state(h, rnd, (step, operation))           # agreement with the oracle
        finally:
            cleanup(conn, ids)
