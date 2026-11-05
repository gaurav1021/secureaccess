"""Phase 3 gate (part 2): property-based, model-based testing of Strategy A.

Each Hypothesis example (see tests/modeltest.py):
  1. creates fresh entities (4 users, 3 groups, 3 folders, 3 documents);
  2. applies a random initial graph and then a random mutation sequence through
     the adapter, one COMMITTED transaction per mutation (grant, revoke,
     add/remove member, move), including cycles, diamonds and FK-valid oddities;
  3. checks each mutation's reported tuple counts against an independent model;
  4. after EVERY mutation asserts: DB active tuples == model, and Strategy A
     agrees with the oracle (evaluated on the model) for expand on every node,
     plus sampled checks and lookups;
  5. at the end replays history: check_at / expand_at at the timestamp recorded
     after each mutation must equal the oracle on that step's model snapshot.

Example count: SECUREACCESS_PROPERTY_EXAMPLES (default 40).
"""

from __future__ import annotations

import os
import random
from datetime import datetime

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from dbutil import cleanup, create_entities
from modeltest import KEYS, Harness, Key, all_nodes, assert_current_state, op
from secureaccess.adapters import CteAdapter
from secureaccess.db import connect
from test_oracle_fixpoint import USERS, shape

pytestmark = pytest.mark.db

EXAMPLES = int(os.environ.get("SECUREACCESS_PROPERTY_EXAMPLES", "40"))


@settings(max_examples=EXAMPLES, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(initial=st.lists(shape, max_size=10), ops=st.lists(op, min_size=1, max_size=12), rnd=st.randoms(use_true_random=False))
def test_cte_agrees_with_oracle_under_random_mutations(initial: list, ops: list, rnd: random.Random) -> None:  # type: ignore[type-arg]
    with connect("dev", autocommit=True) as conn:
        ids = create_entities(conn, KEYS)
        try:
            cte = CteAdapter(conn)
            h = Harness(cte, ids)
            history: list[tuple[datetime, set[Key]]] = []
            for step, operation in enumerate([("grant", s) for s in initial] + ops):
                h.apply(operation)
                (t,) = conn.execute("SELECT clock_timestamp()").fetchone()  # type: ignore[misc]
                history.append((t, set(h.model)))
                assert_current_state(h, rnd, (step, operation))   # after EVERY mutation

            # Replay history with check_at / expand_at against each step's model snapshot.
            nodes = all_nodes(ids)
            users = [h.db("user", u) for u in USERS]
            for t, snapshot in history:
                oracle = h.model_oracle(snapshot)
                for _ in range(4):
                    otype, oid, rel = rnd.choice(nodes)
                    assert cte.expand_at(rel, otype, oid, t) == oracle.expand(rel, otype, oid), (t, otype, oid, rel)
                for _ in range(6):
                    u, (otype, oid, rel) = rnd.choice(users), rnd.choice(nodes)
                    assert cte.check_at(u, rel, otype, oid, t) == oracle.check(u, rel, otype, oid), (t, u, otype, oid, rel)
        finally:
            cleanup(conn, ids)
