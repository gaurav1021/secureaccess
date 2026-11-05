"""Phase 4 gate (part 1): property-based testing of Strategy B under random
mutation sequences, including cycles (nested-group cycles via add_member,
folder-parent cycles via grant/move) and diamonds.

After EVERY committed mutation (see tests/modeltest.py):
  * DB active tuples == independent model; reported tuple counts == model;
  * incremental closure == full rebuild: rebac_closure.diff() is empty;
  * the reported closure counts equal the observed change of the closure rows
    (exactly for single-tuple mutations; net for move, which may insert a row
    via the new parent and delete it via an old one in the same call);
  * Strategy B agrees with the oracle: expand on every node, sampled check and lookup.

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
from secureaccess.adapters import ClosureAdapter
from secureaccess.db import connect
from test_oracle_fixpoint import shape

pytestmark = pytest.mark.db

EXAMPLES = int(os.environ.get("SECUREACCESS_PROPERTY_EXAMPLES", "40"))


def closure_rows(conn: psycopg.Connection, db_ids: list[int]) -> set[tuple[object, ...]]:
    return set(conn.execute(
        """
        SELECT user_id, permission, object_type, object_id
          FROM rebac_closure.closure
         WHERE user_id = ANY(%s) OR object_id = ANY(%s)
        """, (db_ids, db_ids)).fetchall())


@settings(max_examples=EXAMPLES, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(initial=st.lists(shape, max_size=10), ops=st.lists(op, min_size=1, max_size=12), rnd=st.randoms(use_true_random=False))
def test_closure_agrees_with_oracle_and_rebuild_under_random_mutations(
        initial: list, ops: list, rnd: random.Random) -> None:  # type: ignore[type-arg]
    with connect("dev", autocommit=True) as conn:
        ids = create_entities(conn, KEYS)
        db_ids = list(ids.values())
        try:
            closure = ClosureAdapter(conn)
            h = Harness(closure, ids)
            for step, operation in enumerate([("grant", s) for s in initial] + ops):
                before = closure_rows(conn, db_ids)
                if not h.apply(operation):
                    continue
                after = closure_rows(conn, db_ids)
                res = h.last
                assert res is not None and res.closure_inserted is not None and res.closure_deleted is not None
                if operation[0] == "move":
                    assert res.closure_inserted - res.closure_deleted == len(after) - len(before), (step, operation, res)
                else:
                    assert res.closure_inserted == len(after - before), (step, operation, res)
                    assert res.closure_deleted == len(before - after), (step, operation, res)
                assert closure.diff() == [], (step, operation)            # incremental == rebuild
                assert_current_state(h, rnd, (step, operation))           # agreement with the oracle
        finally:
            cleanup(conn, ids)
