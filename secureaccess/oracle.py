"""Pure-Python reference authorizer (the "oracle").

Purpose: ground truth for every strategy's correctness gate. It is written
independently of the SQL strategies: it reads the namespace configuration and
relationship tuples as plain data and evaluates permissions by graph search.
It contains no SQL; `oracle_loader.py` is the only bridge to the database.

Semantics (union-only Zanzibar userset rewrites, CLAUDE.md 4.2):
    A userset node is (object_type, object_id, relation). Its members are the
    union over the relation's rewrite rules:
      this              each ACTIVE direct tuple on the node contributes
                          - subject user:<id> (no subject_relation)  -> that user
                          - subject <type>:<id>#<rel>                -> the members of that node
                          - a bare non-user subject (e.g. folder:3)   -> nothing (it is not a user)
      computed_userset  the members of (same object, computed_relation)
      tuple_to_userset  for each ACTIVE direct tuple (object, tupleset_relation, target)
                        whose subject_relation IS NULL, the members of
                        (target_type, target_id, ttu_relation) - if that relation
                        is defined for target_type; otherwise nothing.
    Tupleset tuples that carry a subject_relation are ignored by tuple_to_userset
    (the tupleset must name objects directly, as in OpenFGA).

Temporal model:
    at is None  -> current state: a tuple is active iff valid_to IS NULL
    at = t      -> historical:    active iff valid_from <= t < valid_to (valid_to NULL = open)

Depth: the number of tuple edges followed (each `this` hop and each
tuple_to_userset hop costs 1; computed_userset hops are free). `min_depth`
returns the shortest such path to the user, so a depth-limited evaluator with
limit L must ALLOW exactly when min_depth <= L.

Known limitations:
- Union only: no intersection or exclusion rewrites.
- The namespace is not versioned: historical checks use the current rules.
- `expand` returns a flat set of user IDs, not Zanzibar's userset tree.
- `lookup` is brute force over all objects of the type that appear in any tuple
  (objects with no tuples can never be accessible, so this is complete).
- Not optimized; intended for small and medium test graphs.
"""

from __future__ import annotations

from collections import ChainMap, deque
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import datetime

Node = tuple[str, int, str]  # (object_type, object_id, relation)

REWRITE_KINDS = ("this", "computed_userset", "tuple_to_userset")


@dataclass(frozen=True)
class RelationTuple:
    """One relationship tuple version: object#relation@subject[#subject_relation] over [valid_from, valid_to)."""

    object_type: str
    object_id: int
    relation: str
    subject_type: str
    subject_id: int
    subject_relation: str | None
    valid_from: datetime
    valid_to: datetime | None = None

    def is_active(self, at: datetime | None) -> bool:
        if at is None:
            return self.valid_to is None
        return self.valid_from <= at and (self.valid_to is None or at < self.valid_to)


@dataclass(frozen=True)
class Rewrite:
    """One union branch of a relation's userset rewrite."""

    kind: str
    computed_relation: str | None = None
    tupleset_relation: str | None = None
    ttu_relation: str | None = None

    def __post_init__(self) -> None:
        if self.kind not in REWRITE_KINDS:
            raise ValueError(f"unsupported rewrite kind {self.kind!r}")


@dataclass(frozen=True)
class Namespace:
    """Valid relations per type and the rewrite rules of each relation."""

    relations: frozenset[tuple[str, str]]
    rewrites: dict[tuple[str, str], frozenset[Rewrite]] = field(hash=False)

    @classmethod
    def from_rows(
        cls,
        relations: Iterable[tuple[str, str]],
        rewrites: Iterable[tuple[str, str, str, str | None, str | None, str | None]],
    ) -> Namespace:
        """Build from (type, relation) rows and (type, relation, kind, computed, tupleset, ttu) rows."""
        rel_set = frozenset(relations)
        grouped: dict[tuple[str, str], set[Rewrite]] = {}
        for object_type, relation, kind, computed, tupleset, ttu in rewrites:
            if (object_type, relation) not in rel_set:
                raise ValueError(f"rewrite for undefined relation {object_type}#{relation}")
            grouped.setdefault((object_type, relation), set()).add(Rewrite(kind, computed, tupleset, ttu))
        return cls(rel_set, {k: frozenset(v) for k, v in grouped.items()})

    def defines(self, object_type: str, relation: str) -> bool:
        return (object_type, relation) in self.relations

    def rules(self, object_type: str, relation: str) -> frozenset[Rewrite]:
        return self.rewrites.get((object_type, relation), frozenset())


@dataclass(frozen=True)
class _Edge:
    """Either a user leaf (user_id set) or a userset node with a hop cost (0 or 1)."""

    cost: int
    node: Node | None = None
    user_id: int | None = None


class Oracle:
    """Breadth-first reference evaluator over the userset graph."""

    def __init__(self, namespace: Namespace, tuples: Iterable[RelationTuple]) -> None:
        self.namespace = namespace
        self.tuples: tuple[RelationTuple, ...] = tuple(tuples)
        self._by_node: dict[Node, list[RelationTuple]] = {}
        self._objects: dict[str, set[int]] = {}
        for t in self.tuples:
            self._by_node.setdefault((t.object_type, t.object_id, t.relation), []).append(t)
            self._objects.setdefault(t.object_type, set()).add(t.object_id)
            self._objects.setdefault(t.subject_type, set()).add(t.subject_id)

    # -- graph -----------------------------------------------------------------

    def _direct(self, node: Node, at: datetime | None) -> Iterator[RelationTuple]:
        """Active direct tuples stored on `node`."""
        return (t for t in self._by_node.get(node, ()) if t.is_active(at))

    def _edges(self, node: Node, at: datetime | None) -> Iterator[_Edge]:
        object_type, object_id, relation = node
        for rule in self.namespace.rules(object_type, relation):
            if rule.kind == "this":
                for t in self._direct(node, at):
                    if t.subject_relation is None:
                        if t.subject_type == "user":
                            yield _Edge(cost=1, user_id=t.subject_id)
                        # bare non-user subject: not a user, contributes nothing
                    elif self.namespace.defines(t.subject_type, t.subject_relation):
                        yield _Edge(cost=1, node=(t.subject_type, t.subject_id, t.subject_relation))
            elif rule.kind == "computed_userset":
                assert rule.computed_relation is not None
                yield _Edge(cost=0, node=(object_type, object_id, rule.computed_relation))
            else:  # tuple_to_userset
                assert rule.tupleset_relation is not None and rule.ttu_relation is not None
                for t in self._direct((object_type, object_id, rule.tupleset_relation), at):
                    if t.subject_relation is None and self.namespace.defines(t.subject_type, rule.ttu_relation):
                        yield _Edge(cost=1, node=(t.subject_type, t.subject_id, rule.ttu_relation))

    def _require(self, object_type: str, relation: str) -> None:
        if not self.namespace.defines(object_type, relation):
            raise ValueError(f"{object_type}#{relation} is not defined in the namespace")

    # -- public API ----------------------------------------------------------------

    def min_depth(
        self, user_id: int, relation: str, object_type: str, object_id: int, at: datetime | None = None
    ) -> int | None:
        """Shortest tuple-edge depth from object#relation to user, or None if unreachable (0-1 BFS)."""
        self._require(object_type, relation)
        start: Node = (object_type, object_id, relation)
        dist: dict[Node, int] = {start: 0}
        queue: deque[tuple[int, Node]] = deque([(0, start)])
        best: int | None = None
        while queue:
            d, node = queue.popleft()
            if d > dist[node] or (best is not None and d + 1 >= best):
                continue  # stale entry, or cannot beat the best path found
            for edge in self._edges(node, at):
                if edge.user_id is not None:
                    if edge.user_id == user_id and (best is None or d + 1 < best):
                        best = d + 1
                    continue
                assert edge.node is not None
                nd = d + edge.cost
                if nd < dist.get(edge.node, nd + 1):
                    dist[edge.node] = nd
                    if edge.cost == 0:
                        queue.appendleft((nd, edge.node))
                    else:
                        queue.append((nd, edge.node))
        return best

    def check(
        self, user_id: int, relation: str, object_type: str, object_id: int, at: datetime | None = None
    ) -> bool:
        """Does user_id have `relation` on object? Current state if at is None."""
        return self.min_depth(user_id, relation, object_type, object_id, at) is not None

    def check_at(self, user_id: int, relation: str, object_type: str, object_id: int, at: datetime) -> bool:
        """Historical check: evaluate only tuples whose [valid_from, valid_to) contains `at`."""
        return self.check(user_id, relation, object_type, object_id, at)

    # -- derived views ----------------------------------------------------------------

    def with_changes(
        self,
        added: Iterable[RelationTuple] = (),
        removed: Iterable[tuple[str, int, str, str, int, str | None]] = (),
    ) -> Oracle:
        """A view of the CURRENT state with `added` tuples activated and the active tuples
        matching the six-column keys in `removed` dropped. It shares this oracle's index and
        copies only the touched nodes, so it is cheap for a few changes on a large graph.
        Only current-state evaluation (at=None) is meaningful on the view; the tuple history
        and `tuples` are not updated."""
        changed: dict[Node, list[RelationTuple]] = {}

        def bucket(node: Node) -> list[RelationTuple]:
            if node not in changed:
                changed[node] = [t for t in self._by_node.get(node, ()) if t.valid_to is None]
            return changed[node]

        for key in removed:
            node = (key[0], key[1], key[2])
            bucket(node)[:] = [t for t in bucket(node)
                               if (t.object_type, t.object_id, t.relation, t.subject_type, t.subject_id,
                                   t.subject_relation) != tuple(key)]
        for t in added:
            if t.valid_to is not None:
                raise ValueError("with_changes adds active tuples only")
            bucket((t.object_type, t.object_id, t.relation)).append(t)
        view = object.__new__(Oracle)
        view.namespace = self.namespace
        view.tuples = self.tuples
        view._objects = self._objects
        view._by_node = ChainMap(changed, self._by_node)   # type: ignore[assignment]
        return view

    def expand(self, relation: str, object_type: str, object_id: int, at: datetime | None = None) -> frozenset[int]:
        """All user IDs that have `relation` on the object (flattened)."""
        self._require(object_type, relation)
        start: Node = (object_type, object_id, relation)
        seen: set[Node] = {start}
        queue: deque[Node] = deque([start])
        users: set[int] = set()
        while queue:
            node = queue.popleft()
            for edge in self._edges(node, at):
                if edge.user_id is not None:
                    users.add(edge.user_id)
                elif edge.node is not None and edge.node not in seen:
                    seen.add(edge.node)
                    queue.append(edge.node)
        return frozenset(users)

    def expand_with_depth(self, relation: str, object_type: str, object_id: int,
                          at: datetime | None = None) -> dict[int, int]:
        """Every user with `relation` on the object, mapped to their min_depth (one 0-1 BFS).

        Equivalent to {u: min_depth(u, ...) for u in expand(...)}; used to sample
        benchmark checks across path depths without one search per user.
        """
        self._require(object_type, relation)
        start: Node = (object_type, object_id, relation)
        dist: dict[Node, int] = {start: 0}
        queue: deque[tuple[int, Node]] = deque([(0, start)])
        users: dict[int, int] = {}
        while queue:
            d, node = queue.popleft()
            if d > dist[node]:
                continue  # stale entry
            for edge in self._edges(node, at):
                if edge.user_id is not None:
                    if d + 1 < users.get(edge.user_id, d + 2):
                        users[edge.user_id] = d + 1
                    continue
                assert edge.node is not None
                nd = d + edge.cost
                if nd < dist.get(edge.node, nd + 1):
                    dist[edge.node] = nd
                    if edge.cost == 0:
                        queue.appendleft((nd, edge.node))
                    else:
                        queue.append((nd, edge.node))
        return users

    def lookup(self, user_id: int, relation: str, object_type: str, at: datetime | None = None) -> frozenset[int]:
        """All object IDs of `object_type` on which the user has `relation` (brute force)."""
        self._require(object_type, relation)
        return frozenset(
            object_id
            for object_id in sorted(self._objects.get(object_type, ()))
            if self.check(user_id, relation, object_type, object_id, at)
        )
