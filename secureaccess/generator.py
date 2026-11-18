"""Seeded, parameterized synthetic authorization graphs (CLAUDE.md 5) and their
bulk load into the benchmark database.

Purpose: produce reproducible graphs of a given SHAPE and SCALE, as plain data
(entities plus relationship tuples), and load them with COPY.

Composition, as fractions of the target tuple count T:
    group memberships      ~0.30 T  users = 0.15 T, each in 2 distinct groups
    group nesting          ~0.015 T groups = users / 10, in `group_depth` levels
    folder parents         ~0.05 T  folders in `folder_depth` levels
    document parents       ~0.35 T  every document in one folder (two on multi-path)
    folder grants to groups ~0.05 T viewer / editor / owner = 70 / 20 / 10 %
    folder grants to users  ~0.05 T
    document grants to users ~0.15 T
  Actual tuple counts are within a few percent of T (see tests); the exact count
  is recorded with every benchmark.

Structure:
    Levels: level i holds a share of the folders (or groups) proportional to
      fanout**i, with at least one per level. Every non-root node gets a parent
      in the level above, chosen at random.
    multi_path_rate: share of non-root folders, documents and non-top groups that
      get a SECOND parent from the level above (diamonds).
    cycle_rate: share of non-top groups that also CONTAIN one of their ancestor
      groups (child#member includes ancestor#member), creating group cycles.
      Folder cycles are not generated (unrealistic for folder hierarchies).

Shapes:
    shallow_wide   group_depth 2, folder_depth 2,  fanout 50, no cycles, multi-path 5 %
    deep_narrow    group_depth 8, folder_depth 16, fanout 1,  no cycles, no multi-path
    cyclic         group_depth 4, folder_depth 4,  fanout 5,  cycles 25 %, multi-path 5 %
    diamond_heavy  group_depth 4, folder_depth 4,  fanout 5,  no cycles, multi-path 50 %
  deep_narrow keeps the longest possible authorization path at 25 tuple edges,
  below Strategy A's default depth limit of 32 (1 document parent + 15 folder
  parents + 1 grant + 7 nestings + 1 membership).

Known limitations:
- Synthetic: the shares above are design choices, not measurements of real
  deployments.
- Only the configured namespace's relations are used (group#member;
  owner/editor/viewer/parent on folders and documents).
"""

from __future__ import annotations

import random
import zlib
from dataclasses import dataclass, field
from datetime import UTC, datetime

import psycopg

SCALES: dict[str, int] = {"S": 1_000, "M": 10_000, "L": 100_000, "XL": 1_000_000}
LOADED_VALID_FROM = datetime(2000, 1, 1, tzinfo=UTC)   # fixed, so later revocations never conflict

TupleRow = tuple[str, int, str, str, int, str | None]   # (object_type, object_id, relation, subject_type, subject_id, subject_relation)


@dataclass(frozen=True)
class Shape:
    name: str
    group_depth: int          # levels of group nesting (1 = flat)
    folder_depth: int         # levels of folders (1 = roots only)
    fanout: int               # growth of level sizes; 1 = equal levels (chains)
    cycle_rate: float
    multi_path_rate: float


SHAPES: dict[str, Shape] = {s.name: s for s in (
    Shape("shallow_wide", group_depth=2, folder_depth=2, fanout=50, cycle_rate=0.0, multi_path_rate=0.05),
    Shape("deep_narrow", group_depth=8, folder_depth=16, fanout=1, cycle_rate=0.0, multi_path_rate=0.0),
    Shape("cyclic", group_depth=4, folder_depth=4, fanout=5, cycle_rate=0.25, multi_path_rate=0.05),
    Shape("diamond_heavy", group_depth=4, folder_depth=4, fanout=5, cycle_rate=0.0, multi_path_rate=0.5),
)}

_RELATIONS = ("viewer", "editor", "owner")
_RELATION_WEIGHTS = (0.7, 0.2, 0.1)


@dataclass
class Graph:
    """A generated graph: entity IDs by type, levels, and the active tuples."""

    shape: str
    scale: str
    seed: int
    users: list[int]
    groups: list[int]
    folders: list[int]
    documents: list[int]
    group_levels: list[list[int]]
    folder_levels: list[list[int]]
    tuples: list[TupleRow] = field(default_factory=list)

    def entity_rows(self) -> list[tuple[str, int]]:
        return ([("user", i) for i in self.users] + [("group", i) for i in self.groups]
                + [("folder", i) for i in self.folders] + [("document", i) for i in self.documents])


def config_seed(base_seed: int, scale: str, shape: str) -> int:
    """Stable per-configuration seed (independent of Python's hash randomization)."""
    return base_seed * 1_000_003 + zlib.crc32(f"{scale}/{shape}".encode())


def _level_sizes(n: int, depth: int, fanout: int) -> list[int]:
    """Split n nodes into `depth` levels with sizes proportional to fanout**i, each at least 1."""
    depth = max(1, min(depth, n))
    weights = [float(fanout) ** i for i in range(depth)]
    total = sum(weights)
    sizes = [max(1, int(n * w / total)) for w in weights]
    sizes[-1] += n - sum(sizes)               # the remainder goes to the deepest level
    while sizes[-1] < 1:                       # (only when rounding overshoots)
        i = max(range(depth - 1), key=lambda k: sizes[k])
        sizes[i] -= 1
        sizes[-1] += 1
    return sizes


def _levels(ids: list[int], sizes: list[int]) -> list[list[int]]:
    out, start = [], 0
    for size in sizes:
        out.append(ids[start:start + size])
        start += size
    return out


def _other(rng: random.Random, pool: list[int], exclude: int) -> int:
    """A random element of pool other than `exclude` (pool has at least two elements)."""
    while True:
        pick = rng.choice(pool)
        if pick != exclude:
            return pick


def generate(shape_name: str, scale: str, base_seed: int = 42, id_offset: int = 0) -> Graph:
    """Generate the graph for (shape, scale). Deterministic for a given base_seed.

    id_offset shifts every entity ID (tests load graphs next to existing data)."""
    shape, target = SHAPES[shape_name], SCALES[scale]
    seed = config_seed(base_seed, scale, shape_name)
    rng = random.Random(seed)
    mp = shape.multi_path_rate

    n_users = max(4, round(0.15 * target))
    n_groups = max(shape.group_depth, round(n_users / 10))
    n_folders = max(shape.folder_depth, round(0.05 * target / (1 + mp)))
    n_docs = max(4, round(0.35 * target / (1 + mp)))

    next_id = iter(range(id_offset + 1, id_offset + 1 + n_users + n_groups + n_folders + n_docs))
    users = [next(next_id) for _ in range(n_users)]
    groups = [next(next_id) for _ in range(n_groups)]
    folders = [next(next_id) for _ in range(n_folders)]
    documents = [next(next_id) for _ in range(n_docs)]
    group_levels = _levels(groups, _level_sizes(n_groups, shape.group_depth, shape.fanout))
    folder_levels = _levels(folders, _level_sizes(n_folders, shape.folder_depth, shape.fanout))

    tuples: dict[TupleRow, None] = {}            # insertion-ordered set: no duplicate tuples

    def add(row: TupleRow) -> None:
        tuples.setdefault(row, None)

    # Group nesting: parent#member includes child#member; second parents; back edges (cycles).
    group_parent: dict[int, int] = {}
    for i in range(1, len(group_levels)):
        above = group_levels[i - 1]
        for g in group_levels[i]:
            parent = rng.choice(above)
            group_parent[g] = parent
            add(("group", parent, "member", "group", g, "member"))
            if len(above) > 1 and rng.random() < mp:
                add(("group", _other(rng, above, parent), "member", "group", g, "member"))
            if rng.random() < shape.cycle_rate:
                ancestors, a = [], parent
                while a is not None:
                    ancestors.append(a)
                    a = group_parent.get(a)
                add(("group", g, "member", "group", rng.choice(ancestors), "member"))

    # Memberships: each user in two distinct groups.
    for u in users:
        for g in rng.sample(groups, min(2, len(groups))):
            add(("group", g, "member", "user", u, None))

    # Folder hierarchy (child#parent -> parent folder), with second parents.
    for i in range(1, len(folder_levels)):
        above = folder_levels[i - 1]
        for f in folder_levels[i]:
            parent = rng.choice(above)
            add(("folder", f, "parent", "folder", parent, None))
            if len(above) > 1 and rng.random() < mp:
                add(("folder", f, "parent", "folder", _other(rng, above, parent), None))

    # Documents in folders (uniform over all folders), with second parents.
    for d in documents:
        parent = rng.choice(folders)
        add(("document", d, "parent", "folder", parent, None))
        if len(folders) > 1 and rng.random() < mp:
            add(("document", d, "parent", "folder", _other(rng, folders, parent), None))

    def relation() -> str:
        return rng.choices(_RELATIONS, _RELATION_WEIGHTS)[0]

    # Grants.
    for _ in range(round(0.05 * target)):
        add(("folder", rng.choice(folders), relation(), "group", rng.choice(groups), "member"))
    for _ in range(round(0.05 * target)):
        add(("folder", rng.choice(folders), relation(), "user", rng.choice(users), None))
    for _ in range(round(0.15 * target)):
        add(("document", rng.choice(documents), relation(), "user", rng.choice(users), None))

    return Graph(shape=shape_name, scale=scale, seed=seed, users=users, groups=groups, folders=folders,
                 documents=documents, group_levels=group_levels, folder_levels=folder_levels,
                 tuples=list(tuples))


# --- loading -------------------------------------------------------------------------

def reset_bench(conn: psycopg.Connection) -> None:
    """Empty every data table of the BENCHMARK database (namespace configuration is kept).

    Refuses to run anywhere but secureaccess_bench."""
    row = conn.execute("SELECT current_database()").fetchone()
    if row is None or row[0] != "secureaccess_bench":
        raise RuntimeError(f"reset_bench refuses to run on {row[0] if row else '?'!r}")
    conn.execute(
        """
        TRUNCATE rbac.role_permissions, rbac.user_roles, rbac.permissions, rbac.roles,
                 rebac_closure.closure,
                 public.relationship_tuples, public.users, public.groups, public.objects, public.entities
          RESTART IDENTITY
        """
    )


def load_graph(conn: psycopg.Connection, graph: Graph, advance_sequence: bool = True) -> None:
    """Bulk-load the graph's entities and tuples with COPY (tuples valid from LOADED_VALID_FROM).

    Does not build Strategy B/C state; callers run rebuild() and VACUUM ANALYZE.
    advance_sequence=False skips moving the entity ID sequence past the loaded IDs
    (setval is not transactional; tests that roll back must not move it)."""
    with conn.cursor() as cur:
        with cur.copy("COPY public.entities (entity_type, entity_id) FROM STDIN") as cp:
            for row in graph.entity_rows():
                cp.write_row(row)
        with cur.copy("COPY public.users (user_id, entity_type, display_name) FROM STDIN") as cp:
            for i in graph.users:
                cp.write_row((i, "user", f"user {i}"))
        with cur.copy("COPY public.groups (group_id, entity_type, display_name) FROM STDIN") as cp:
            for i in graph.groups:
                cp.write_row((i, "group", f"group {i}"))
        with cur.copy("COPY public.objects (object_id, object_type, display_name) FROM STDIN") as cp:
            for i in graph.folders:
                cp.write_row((i, "folder", f"folder {i}"))
            for i in graph.documents:
                cp.write_row((i, "document", f"document {i}"))
        with cur.copy("COPY public.relationship_tuples (object_type, object_id, relation, subject_type, "
                      "subject_id, subject_relation, valid_from) FROM STDIN") as cp:
            for t in graph.tuples:
                cp.write_row((*t, LOADED_VALID_FROM))
        if advance_sequence:   # later create_* calls must not reuse a loaded ID
            cur.execute("SELECT setval(pg_get_serial_sequence('public.entities', 'entity_id'), "
                        "(SELECT max(entity_id) FROM public.entities))")
