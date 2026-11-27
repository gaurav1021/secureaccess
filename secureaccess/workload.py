"""Benchmark workloads built from a generated graph (CLAUDE.md 6).

Purpose: deterministic, strategy-independent operation lists, so every strategy
runs exactly the same operations.

Checks: half ALLOW, half DENY. Ground truth and path depth come from the oracle
(`expand_with_depth`). Allows are spread over path depths round-robin, so every
depth that occurs in the graph is represented, not just the most common one.
Denies are drawn for the same sampled objects, so allow and deny checks see the
same object mix.

Writes: each write is a PAIR, "do" plus an "undo" that restores the previous
current state:
    grant_user_document   grant a user viewer on a document they had no direct grant on / revoke it
    revoke_user_document  revoke an existing direct user grant on a document / re-grant it
    grant_group_folder    grant a group viewer on a folder it had no grant on / revoke it
    revoke_group_folder   revoke an existing group grant on a folder / re-grant it
    add_member            add a user to a group they were not directly in / remove them
    remove_member         remove an existing direct membership / re-add it
    move_document         move a single-parent document to another folder / move it back
  Because every pair restores the current tuple state, the derived state of
  Strategies B and C stays valid between strategies (a revoke-then-re-grant
  leaves a revoked history row behind; current state is unchanged).

Known limitations:
- Check targets are folders and documents (owner/editor/viewer); group#member
  checks are not part of the check workload.
- move_document uses only single-parent documents, so one move restores it.
- The oracle runs in memory over every tuple; building workloads for very
  large graphs takes time and memory.

Labels while a write is pending: `pending_label` gives the oracle's answer for a
check on the state after a write pair's "do" (used by the mixed workload, whose
reads run between a do and its undo). Union-only rewrites are monotone, so a
grant can only turn a DENY into an ALLOW and a revoke only the reverse; the other
cases keep the loaded-state label without a search.
"""

from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime

from secureaccess.generator import Graph
from secureaccess.oracle import Oracle, RelationTuple

CHECK_RELATIONS = ("viewer", "editor", "owner")
CHECK_RELATION_WEIGHTS = (0.6, 0.25, 0.15)
WRITE_TYPES = ("grant_user_document", "revoke_user_document", "grant_group_folder", "revoke_group_folder",
               "add_member", "remove_member", "move_document")


@dataclass(frozen=True)
class CheckOp:
    user_id: int
    relation: str
    object_type: str
    object_id: int
    expected: bool
    depth: int | None          # oracle min_depth (tuple edges); None for DENY


@dataclass(frozen=True)
class Mutation:
    method: str                 # Authorizer method: grant, revoke, add_member, remove_member, move
    args: tuple[object, ...]


@dataclass(frozen=True)
class WriteOp:
    kind: str                   # one of WRITE_TYPES
    do: Mutation
    undo: Mutation


def _object_nodes(graph: Graph, rng: random.Random) -> tuple[str, int, str]:
    """A random check target: 70 % documents, 30 % folders; relation by CHECK_RELATION_WEIGHTS."""
    if rng.random() < 0.7:
        otype, oid = "document", rng.choice(graph.documents)
    else:
        otype, oid = "folder", rng.choice(graph.folders)
    return otype, oid, rng.choices(CHECK_RELATIONS, CHECK_RELATION_WEIGHTS)[0]


def build_checks(graph: Graph, oracle: Oracle, n: int, rng: random.Random,
                 objects_to_sample: int | None = None, per_object_depth_cap: int = 20) -> list[CheckOp]:
    """n checks: n//2 ALLOW spread round-robin over path depths, the rest DENY, shuffled."""
    k = objects_to_sample or max(50, n // 4)
    targets = [_object_nodes(graph, rng) for _ in range(k)]
    by_depth: dict[int, list[CheckOp]] = defaultdict(list)
    allowed: list[dict[int, int]] = []
    for otype, oid, rel in targets:
        reach = oracle.expand_with_depth(rel, otype, oid)
        allowed.append(reach)
        per_depth: dict[int, list[int]] = defaultdict(list)
        for u, d in reach.items():
            per_depth[d].append(u)
        for d, us in per_depth.items():
            us.sort()
            for u in rng.sample(us, min(per_object_depth_cap, len(us))):
                by_depth[d].append(CheckOp(u, rel, otype, oid, True, d))

    allows: list[CheckOp] = []
    depths = sorted(by_depth)
    if depths:
        pools = {d: rng.sample(by_depth[d], len(by_depth[d])) for d in depths}   # shuffled copies
        cursor = dict.fromkeys(depths, 0)
        while len(allows) < n // 2:
            for d in depths:
                if len(allows) == n // 2:
                    break
                pool = pools[d]
                allows.append(pool[cursor[d] % len(pool)])   # wraps around (repeats) for rare depths
                cursor[d] += 1

    denies: list[CheckOp] = []
    users = graph.users
    while len(denies) < n - len(allows):
        i = rng.randrange(len(targets))
        u = rng.choice(users)
        if u not in allowed[i]:
            otype, oid, rel = targets[i]
            denies.append(CheckOp(u, rel, otype, oid, False, None))

    ops = allows + denies
    rng.shuffle(ops)
    return ops


def build_lookups(graph: Graph, n: int, rng: random.Random) -> list[tuple[int, str, str]]:
    """(user_id, relation, object_type): viewer on documents (80 %) or folders (20 %)."""
    return [(rng.choice(graph.users), "viewer", "document" if rng.random() < 0.8 else "folder") for _ in range(n)]


def build_expands(graph: Graph, n: int, rng: random.Random) -> list[tuple[str, str, int]]:
    """(relation, object_type, object_id): viewer of a document (80 %) or folder (20 %)."""
    out = []
    for _ in range(n):
        if rng.random() < 0.8:
            out.append(("viewer", "document", rng.choice(graph.documents)))
        else:
            out.append(("viewer", "folder", rng.choice(graph.folders)))
    return out


def build_writes(graph: Graph, per_type: int, rng: random.Random) -> list[WriteOp]:
    """per_type write pairs of every WRITE_TYPES kind, interleaved by kind."""
    active = set(graph.tuples)
    user_doc = sorted(t for t in active if t[0] == "document" and t[3] == "user")
    group_folder = sorted(t for t in active if t[0] == "folder" and t[3] == "group")
    memberships = sorted(t for t in active if t[0] == "group" and t[3] == "user")
    parents: dict[int, list[int]] = defaultdict(list)
    for t in active:
        if t[0] == "document" and t[2] == "parent":
            parents[t[1]].append(t[4])
    single_parent = sorted(d for d, ps in parents.items() if len(ps) == 1)

    def fresh(make: object) -> tuple[object, ...]:
        while True:
            row = make()   # type: ignore[operator]
            if row not in active:
                return row

    by_kind: dict[str, list[WriteOp]] = {k: [] for k in WRITE_TYPES}
    for _ in range(per_type):
        t = fresh(lambda: ("document", rng.choice(graph.documents), "viewer", "user", rng.choice(graph.users), None))
        by_kind["grant_user_document"].append(WriteOp("grant_user_document", Mutation("grant", t), Mutation("revoke", t)))
        t = rng.choice(user_doc)
        by_kind["revoke_user_document"].append(WriteOp("revoke_user_document", Mutation("revoke", t), Mutation("grant", t)))
        t = fresh(lambda: ("folder", rng.choice(graph.folders), "viewer", "group", rng.choice(graph.groups), "member"))
        by_kind["grant_group_folder"].append(WriteOp("grant_group_folder", Mutation("grant", t), Mutation("revoke", t)))
        t = rng.choice(group_folder)
        by_kind["revoke_group_folder"].append(WriteOp("revoke_group_folder", Mutation("revoke", t), Mutation("grant", t)))
        t = fresh(lambda: ("group", rng.choice(graph.groups), "member", "user", rng.choice(graph.users), None))
        args = (t[1], "user", t[4], None)
        by_kind["add_member"].append(WriteOp("add_member", Mutation("add_member", args), Mutation("remove_member", args)))
        t = rng.choice(memberships)
        args = (t[1], "user", t[4], None)
        by_kind["remove_member"].append(WriteOp("remove_member", Mutation("remove_member", args), Mutation("add_member", args)))
        d = rng.choice(single_parent)
        old = parents[d][0]
        new = rng.choice(graph.folders)
        while new == old:
            new = rng.choice(graph.folders)
        by_kind["move_document"].append(WriteOp("move_document", Mutation("move", ("document", d, new)),
                                                Mutation("move", ("document", d, old))))
    return [by_kind[k][i] for i in range(per_type) for k in WRITE_TYPES]


# --- oracle labels while a write is pending ------------------------------------------------

ADDING = {"grant", "add_member"}          # mutations that only add edges
REMOVING = {"revoke", "remove_member"}    # mutations that only remove edges


def oracle_after(oracle: Oracle, m: Mutation) -> Oracle:
    """The oracle's current state after applying mutation `m` (same semantics as the
    strategies' grant/revoke/add_member/remove_member/move)."""
    if m.method in ("grant", "revoke"):
        key = tuple(m.args)
    elif m.method in ("add_member", "remove_member"):
        group_id, subject_type, subject_id, subject_relation = m.args
        key = ("group", group_id, "member", subject_type, subject_id, subject_relation)
    elif m.method == "move":
        object_type, object_id, new_parent = m.args
        node = (object_type, object_id, "parent")
        target = (object_type, object_id, "parent", "folder", new_parent, None)
        active = [(t.object_type, t.object_id, t.relation, t.subject_type, t.subject_id, t.subject_relation)
                  for t in oracle._direct(node, None)]
        removed = [k for k in active if k != target]
        added = [] if target in active else [RelationTuple(*target, valid_from=datetime(2000, 1, 1, tzinfo=UTC))]
        return oracle.with_changes(added=added, removed=removed)
    else:
        raise ValueError(f"unknown mutation {m.method!r}")
    if m.method in ADDING:
        return oracle.with_changes(added=[RelationTuple(*key, valid_from=datetime(2000, 1, 1, tzinfo=UTC))])  # type: ignore[arg-type]
    return oracle.with_changes(removed=[key])  # type: ignore[list-item]


def pending_label(view: Oracle, m: Mutation, c: CheckOp) -> bool:
    """Oracle answer for check `c` once mutation `m` is applied; `view` = oracle_after(oracle, m)."""
    if m.method in ADDING and c.expected:
        return True                    # adding edges never removes access
    if m.method in REMOVING and not c.expected:
        return False                   # removing edges never grants access
    return view.check(c.user_id, c.relation, c.object_type, c.object_id)
