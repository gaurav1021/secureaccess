"""Independent cross-check evaluator: least fixpoint by naive saturation.

Purpose: validate the oracle itself. The oracle is the ground truth for every
later gate, so its BFS is compared against a deliberately different algorithm:
Kleene iteration of the (monotone, union-only) rewrite equations until no
userset changes. Monotonicity guarantees convergence to the least fixpoint,
which is the correct answer even on cyclic graphs.

Shares only the data classes (Namespace, RelationTuple) with the oracle; the
evaluation logic, including the temporal predicate, is re-implemented here.
The edge semantics are the same as documented in `secureaccess/oracle.py`.

Known limitations: O(iterations x nodes x tuples); tests only.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime

from secureaccess.oracle import Namespace, RelationTuple

Node = tuple[str, int, str]


def _active(t: RelationTuple, at: datetime | None) -> bool:
    if at is None:
        return t.valid_to is None
    if at < t.valid_from:
        return False
    return t.valid_to is None or at < t.valid_to


def evaluate(namespace: Namespace, tuples: Iterable[RelationTuple], at: datetime | None) -> dict[Node, frozenset[int]]:
    """Map every userset node of every entity mentioned by an active tuple to its member user IDs."""
    active = [t for t in tuples if _active(t, at)]
    entities = {(t.object_type, t.object_id) for t in active} | {(t.subject_type, t.subject_id) for t in active}
    nodes = [(et, eid, rel) for (et, eid) in entities for (rt, rel) in namespace.relations if rt == et]
    members: dict[Node, set[int]] = {n: set() for n in nodes}

    direct: dict[Node, list[RelationTuple]] = {}
    for t in active:
        direct.setdefault((t.object_type, t.object_id, t.relation), []).append(t)

    def get(node: Node) -> set[int]:
        return members.get(node, set())

    changed = True
    while changed:
        changed = False
        for node in nodes:
            et, eid, rel = node
            new: set[int] = set()
            for rule in namespace.rules(et, rel):
                if rule.kind == "this":
                    for t in direct.get(node, []):
                        if t.subject_relation is None:
                            if t.subject_type == "user":
                                new.add(t.subject_id)
                        else:
                            new |= get((t.subject_type, t.subject_id, t.subject_relation))
                elif rule.kind == "computed_userset":
                    new |= get((et, eid, rule.computed_relation or ""))
                elif rule.kind == "tuple_to_userset":
                    for t in direct.get((et, eid, rule.tupleset_relation or ""), []):
                        if t.subject_relation is None:
                            new |= get((t.subject_type, t.subject_id, rule.ttu_relation or ""))
            if new != members[node]:
                members[node] = new
                changed = True
    return {n: frozenset(s) for n, s in members.items()}
