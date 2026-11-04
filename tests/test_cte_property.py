"""Phase 3 gate (part 2): property-based, model-based testing of Strategy A.

Each Hypothesis example:
  1. creates fresh entities (4 users, 3 groups, 3 folders, 3 documents);
  2. applies a random initial graph and then a random mutation sequence through
     the adapter, one COMMITTED transaction per mutation (grant, revoke,
     add/remove member, move), including cycles, diamonds and FK-valid oddities;
  3. maintains an independent Python model of the active tuple set and checks
     the mutation's reported counts against it;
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
from datetime import UTC, datetime

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from dbutil import IdMap, cleanup, create_entities
from fixtures.handbuilt import SPEC_NAMESPACE
from secureaccess.adapters import CteAdapter, MutationResult
from secureaccess.db import connect
from secureaccess.oracle import Oracle, RelationTuple
from test_oracle_fixpoint import DOCS, FOLDERS, GROUPS, USERS, grantee, shape

pytestmark = pytest.mark.db

EXAMPLES = int(os.environ.get("SECUREACCESS_PROPERTY_EXAMPLES", "40"))
KEYS = ([("user", i) for i in USERS] + [("group", i) for i in GROUPS]
        + [("folder", i) for i in FOLDERS] + [("document", i) for i in DOCS])
EPOCH = datetime(2000, 1, 1, tzinfo=UTC)  # dummy valid_from for model tuples (current-state oracle)

Key = tuple[str, int, str, str, int, str | None]   # (otype, oid, rel, stype, sid, srel) in fixture IDs

op = st.one_of(
    st.tuples(st.just("grant"), shape),
    st.tuples(st.just("grant"), shape),
    st.tuples(st.just("revoke_existing"), st.integers(0, 1000)),
    st.tuples(st.just("revoke_existing"), st.integers(0, 1000)),
    st.tuples(st.just("revoke_random"), shape),
    st.tuples(st.just("add_member"), st.sampled_from(GROUPS), grantee),
    st.tuples(st.just("remove_member_existing"), st.integers(0, 1000)),
    st.tuples(st.just("move"), st.sampled_from([("folder", i) for i in FOLDERS] + [("document", i) for i in DOCS]),
              st.sampled_from(FOLDERS)),
)


def key_of(s: tuple) -> Key:  # type: ignore[type-arg]
    (otype, oid), rel, (stype, sid, srel) = s
    return (otype, oid, rel, stype, sid, srel)


class Harness:
    def __init__(self, cte: CteAdapter, ids: IdMap) -> None:
        self.cte, self.ids = cte, ids
        self.model: set[Key] = set()

    def db(self, etype: str, fid: int) -> int:
        return self.ids[(etype, fid)]

    def dbkey(self, k: Key) -> tuple[object, ...]:
        return (k[0], self.db(k[0], k[1]), k[2], k[3], self.db(k[3], k[4]), k[5])

    # Each method applies a mutation to the DB and to the model; returns (actual, expected) counts.
    def grant(self, k: Key) -> tuple[MutationResult, MutationResult]:
        expected = MutationResult(0 if k in self.model else 1, 0)
        self.model.add(k)
        return self.cte.grant(*self.dbkey(k)), expected  # type: ignore[arg-type]

    def revoke(self, k: Key) -> tuple[MutationResult, MutationResult]:
        expected = MutationResult(0, 1 if k in self.model else 0)
        self.model.discard(k)
        return self.cte.revoke(*self.dbkey(k)), expected  # type: ignore[arg-type]

    def add_member(self, gid: int, subj: tuple[str, int, str | None]) -> tuple[MutationResult, MutationResult]:
        k: Key = ("group", gid, "member", subj[0], subj[1], subj[2])
        expected = MutationResult(0 if k in self.model else 1, 0)
        self.model.add(k)
        return self.cte.add_member(self.db("group", gid), subj[0], self.db(subj[0], subj[1]), subj[2]), expected

    def remove_member(self, k: Key) -> tuple[MutationResult, MutationResult]:
        expected = MutationResult(0, 1 if k in self.model else 0)
        self.model.discard(k)
        return self.cte.remove_member(self.db("group", k[1]), k[3], self.db(k[3], k[4]), k[5]), expected

    def move(self, obj: tuple[str, int], folder: int) -> tuple[MutationResult, MutationResult]:
        new: Key = (obj[0], obj[1], "parent", "folder", folder, None)
        old = {k for k in self.model if k[:3] == (obj[0], obj[1], "parent") and k != new}
        expected = MutationResult(0 if new in self.model else 1, len(old))
        self.model -= old
        self.model.add(new)
        return self.cte.move(obj[0], self.db(*obj), self.db("folder", folder)), expected

    def apply(self, operation: tuple) -> None:  # type: ignore[type-arg]
        kind = operation[0]
        active = sorted(self.model, key=repr)
        members = [k for k in active if k[:1] == ("group",)]
        if kind == "grant":
            got, want = self.grant(key_of(operation[1]))
        elif kind == "revoke_random":
            got, want = self.revoke(key_of(operation[1]))
        elif kind == "revoke_existing":
            if not active:
                return
            got, want = self.revoke(active[operation[1] % len(active)])
        elif kind == "add_member":
            got, want = self.add_member(operation[1], operation[2])
        elif kind == "remove_member_existing":
            if not members:
                return
            got, want = self.remove_member(members[operation[1] % len(members)])
        else:
            got, want = self.move(operation[1], operation[2])
        assert got == want, (operation, got, want)

    def model_oracle(self, model: set[Key]) -> Oracle:
        return Oracle(SPEC_NAMESPACE, [RelationTuple(*self.dbkey(k), valid_from=EPOCH) for k in model])  # type: ignore[arg-type,misc]


def all_nodes(ids: IdMap) -> list[tuple[str, int, str]]:
    return [(etype, db, rel) for (etype, _), db in ids.items()
            for (rtype, rel) in SPEC_NAMESPACE.relations if rtype == etype]


def assert_current_state(h: Harness, rnd: random.Random, step: object) -> None:
    conn = h.cte.conn
    db_active = set(conn.execute(
        """
        SELECT object_type, object_id, relation, subject_type, subject_id, subject_relation
          FROM public.relationship_tuples
         WHERE valid_to IS NULL AND (object_id = ANY(%s) OR subject_id = ANY(%s))
        """, (list(h.ids.values()), list(h.ids.values()))).fetchall())
    assert db_active == {h.dbkey(k) for k in h.model}, step

    oracle = h.model_oracle(h.model)
    users = [h.db("user", u) for u in USERS]
    nodes = all_nodes(h.ids)
    for otype, oid, rel in nodes:
        assert h.cte.expand(rel, otype, oid) == oracle.expand(rel, otype, oid), (step, otype, oid, rel)
    for _ in range(10):
        u, (otype, oid, rel) = rnd.choice(users), rnd.choice(nodes)
        assert h.cte.check(u, rel, otype, oid) == oracle.check(u, rel, otype, oid), (step, u, otype, oid, rel)
    for _ in range(2):
        u, (rtype, rel) = rnd.choice(users), rnd.choice(sorted(SPEC_NAMESPACE.relations))
        assert h.cte.lookup(u, rel, rtype) == oracle.lookup(u, rel, rtype), (step, u, rtype, rel)


@settings(max_examples=EXAMPLES, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(initial=st.lists(shape, max_size=10), ops=st.lists(op, min_size=1, max_size=12), rnd=st.randoms(use_true_random=False))
def test_cte_agrees_with_oracle_under_random_mutations(initial: list, ops: list, rnd: random.Random) -> None:  # type: ignore[type-arg]
    with connect("dev", autocommit=True) as conn:
        ids = create_entities(conn, KEYS)
        try:
            h = Harness(CteAdapter(conn), ids)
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
                    assert h.cte.expand_at(rel, otype, oid, t) == oracle.expand(rel, otype, oid), (t, otype, oid, rel)
                for _ in range(6):
                    u, (otype, oid, rel) = rnd.choice(users), rnd.choice(nodes)
                    assert h.cte.check_at(u, rel, otype, oid, t) == oracle.check(u, rel, otype, oid), (t, u, otype, oid, rel)
        finally:
            cleanup(conn, ids)
