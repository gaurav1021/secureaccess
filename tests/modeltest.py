"""Shared model-based testing harness for strategy adapters.

A Hypothesis example creates fresh entities (4 users, 3 groups, 3 folders,
3 documents), then applies random mutations through an adapter, one COMMITTED
transaction per mutation. `Harness` mirrors every mutation in an independent
Python model of the active tuple set and checks the reported TUPLE counts;
`assert_current_state` compares the database and the strategy's answers with
the oracle evaluated on the model.
"""

from __future__ import annotations

import random
from datetime import UTC, datetime

from hypothesis import strategies as st

from dbutil import IdMap
from fixtures.handbuilt import SPEC_NAMESPACE
from secureaccess.adapters import Authorizer, MutationResult
from secureaccess.oracle import Oracle, RelationTuple
from test_oracle_fixpoint import DOCS, FOLDERS, GROUPS, USERS, grantee, shape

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
    def __init__(self, adapter: Authorizer, ids: IdMap) -> None:
        self.adapter, self.ids = adapter, ids
        self.model: set[Key] = set()
        self.last: MutationResult | None = None   # result of the last mutation that was executed

    def db(self, etype: str, fid: int) -> int:
        return self.ids[(etype, fid)]

    def dbkey(self, k: Key) -> tuple[object, ...]:
        return (k[0], self.db(k[0], k[1]), k[2], k[3], self.db(k[3], k[4]), k[5])

    # Each method mutates the DB through the adapter and the model; returns (actual, expected tuple counts).
    def _grant(self, k: Key) -> tuple[MutationResult, tuple[int, int]]:
        expected = (0 if k in self.model else 1, 0)
        self.model.add(k)
        return self.adapter.grant(*self.dbkey(k)), expected  # type: ignore[arg-type]

    def _revoke(self, k: Key) -> tuple[MutationResult, tuple[int, int]]:
        expected = (0, 1 if k in self.model else 0)
        self.model.discard(k)
        return self.adapter.revoke(*self.dbkey(k)), expected  # type: ignore[arg-type]

    def _add_member(self, gid: int, subj: tuple[str, int, str | None]) -> tuple[MutationResult, tuple[int, int]]:
        k: Key = ("group", gid, "member", subj[0], subj[1], subj[2])
        expected = (0 if k in self.model else 1, 0)
        self.model.add(k)
        return self.adapter.add_member(self.db("group", gid), subj[0], self.db(subj[0], subj[1]), subj[2]), expected

    def _remove_member(self, k: Key) -> tuple[MutationResult, tuple[int, int]]:
        expected = (0, 1 if k in self.model else 0)
        self.model.discard(k)
        return self.adapter.remove_member(self.db("group", k[1]), k[3], self.db(k[3], k[4]), k[5]), expected

    def _move(self, obj: tuple[str, int], folder: int) -> tuple[MutationResult, tuple[int, int]]:
        new: Key = (obj[0], obj[1], "parent", "folder", folder, None)
        old = {k for k in self.model if k[:3] == (obj[0], obj[1], "parent") and k != new}
        expected = (0 if new in self.model else 1, len(old))
        self.model -= old
        self.model.add(new)
        return self.adapter.move(obj[0], self.db(*obj), self.db("folder", folder)), expected

    def apply(self, operation: tuple) -> bool:  # type: ignore[type-arg]
        """Apply one operation. Returns False if it was skipped (nothing to revoke)."""
        kind = operation[0]
        active = sorted(self.model, key=repr)
        members = [k for k in active if k[:1] == ("group",)]
        if kind == "grant":
            got, want = self._grant(key_of(operation[1]))
        elif kind == "revoke_random":
            got, want = self._revoke(key_of(operation[1]))
        elif kind == "revoke_existing":
            if not active:
                return False
            got, want = self._revoke(active[operation[1] % len(active)])
        elif kind == "add_member":
            got, want = self._add_member(operation[1], operation[2])
        elif kind == "remove_member_existing":
            if not members:
                return False
            got, want = self._remove_member(members[operation[1] % len(members)])
        else:
            got, want = self._move(operation[1], operation[2])
        assert (got.tuples_inserted, got.tuples_revoked) == want, (operation, got, want)
        self.last = got
        return True

    def model_oracle(self, model: set[Key]) -> Oracle:
        return Oracle(SPEC_NAMESPACE, [RelationTuple(*self.dbkey(k), valid_from=EPOCH)  # type: ignore[arg-type,misc]
                                       for k in model])


def all_nodes(ids: IdMap) -> list[tuple[str, int, str]]:
    return [(etype, db, rel) for (etype, _), db in ids.items()
            for (rtype, rel) in SPEC_NAMESPACE.relations if rtype == etype]


def assert_current_state(h: Harness, rnd: random.Random, step: object) -> None:
    """DB active tuples == model; expand on every node, sampled check and lookup == oracle(model)."""
    conn = h.adapter.conn  # type: ignore[attr-defined]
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
        assert h.adapter.expand(rel, otype, oid) == oracle.expand(rel, otype, oid), (step, otype, oid, rel)
    for _ in range(10):
        u, (otype, oid, rel) = rnd.choice(users), rnd.choice(nodes)
        assert h.adapter.check(u, rel, otype, oid) == oracle.check(u, rel, otype, oid), (step, u, otype, oid, rel)
    for _ in range(2):
        u, (rtype, rel) = rnd.choice(users), rnd.choice(sorted(SPEC_NAMESPACE.relations))
        assert h.adapter.lookup(u, rel, rtype) == oracle.lookup(u, rel, rtype), (step, u, rtype, rel)
