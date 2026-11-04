"""Cross-check: the BFS oracle agrees with an independent least-fixpoint evaluator
on random small graphs (cycles, diamonds, revoked tuples, FK-valid oddities),
for current state and for historical points in time.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from hypothesis import given, settings
from hypothesis import strategies as st

from fixtures.handbuilt import SCENARIOS, SPEC_NAMESPACE, T0, TB
from reference_fixpoint import evaluate
from secureaccess.oracle import Oracle, RelationTuple

USERS = [1, 2, 3, 4]
GROUPS = [10, 11, 12]
FOLDERS = [30, 31, 32]
DOCS = [40, 41, 42]
TIMES = [T0 + timedelta(days=d) for d in range(5)]
PROBES: list[datetime | None] = [None, TB, *TIMES]

user = st.sampled_from(USERS).map(lambda i: ("user", i, None))
group_userset = st.sampled_from(GROUPS).map(lambda i: ("group", i, "member"))
grantee = st.one_of(user, group_userset)
obj = st.one_of(st.sampled_from(FOLDERS).map(lambda i: ("folder", i)), st.sampled_from(DOCS).map(lambda i: ("document", i)))

# (object_type, object_id, relation, subject) shapes
membership = st.tuples(st.sampled_from(GROUPS).map(lambda i: ("group", i)), st.just("member"), grantee)
grant = st.tuples(obj, st.sampled_from(["owner", "editor", "viewer"]), grantee)
parent = st.tuples(obj, st.just("parent"), st.sampled_from(FOLDERS).map(lambda i: ("folder", i, None)))
odd = st.one_of(
    st.tuples(obj, st.just("parent"), user),                                                     # user as parent
    st.tuples(obj, st.just("viewer"), st.sampled_from(FOLDERS).map(lambda i: ("folder", i, None))),  # bare folder
    st.tuples(obj, st.just("parent"), st.sampled_from(FOLDERS).map(lambda i: ("folder", i, "viewer"))),
    st.tuples(st.sampled_from(GROUPS).map(lambda i: ("group", i)), st.just("member"),
              st.sampled_from(GROUPS).map(lambda i: ("group", i, None))),                        # bare group
)
shape = st.one_of(membership, membership, grant, grant, parent, parent, odd)


@st.composite
def relation_tuple(draw: st.DrawFn) -> RelationTuple:
    (otype, oid), rel, (stype, sid, srel) = draw(shape)
    start = draw(st.integers(0, len(TIMES) - 1))
    end = draw(st.one_of(st.none(), st.integers(start + 1, len(TIMES))))
    valid_to = None if end is None else (TIMES[end] if end < len(TIMES) else TIMES[-1] + timedelta(days=1))
    return RelationTuple(otype, oid, rel, stype, sid, srel, TIMES[start], valid_to)


def _assert_agrees(tuples: list[RelationTuple]) -> None:
    oracle = Oracle(SPEC_NAMESPACE, tuples)
    for at in PROBES:
        truth = evaluate(SPEC_NAMESPACE, tuples, at)
        for (otype, rel) in SPEC_NAMESPACE.relations:
            ids = GROUPS if otype == "group" else FOLDERS if otype == "folder" else DOCS
            for oid in ids:
                expected = truth.get((otype, oid, rel), frozenset())
                assert oracle.expand(rel, otype, oid, at) == expected, (otype, oid, rel, at)
                for u in USERS:
                    assert oracle.check(u, rel, otype, oid, at) == (u in expected), (u, otype, oid, rel, at)


@settings(max_examples=300, deadline=None)
@given(st.lists(relation_tuple(), min_size=0, max_size=25))
def test_oracle_matches_fixpoint_on_random_graphs(tuples: list[RelationTuple]) -> None:
    _assert_agrees(tuples)


def test_oracle_matches_fixpoint_on_handbuilt_scenarios() -> None:
    for scenario in SCENARIOS:
        tuples = list(scenario.tuples)
        oracle = Oracle(SPEC_NAMESPACE, tuples)
        for at in PROBES:
            truth = evaluate(SPEC_NAMESPACE, tuples, at)
            for (otype, oid, rel), members in truth.items():
                assert oracle.expand(rel, otype, oid, at) == members, (scenario.name, otype, oid, rel, at)
