"""Hand-built authorization scenarios with hand-derived expected answers.

Purpose: strategy-agnostic fixtures (CLAUDE.md 5). The oracle must pass all of
them in Phase 2; every SQL strategy must pass them in Phases 3-5.

Rules for this file:
- Every `expected` value is written by hand from the scenario description,
  never computed by an evaluator.
- IDs are plain integers chosen per scenario (users 1-9, groups 10-19,
  folders 30-39, documents 40-49), except the seed scenario, which uses
  `SEED_IDS` and is remapped to real database IDs by the DB-backed test.
- Timestamps: TB < T0 < T1 < T2 < T3 < T4, one day apart. Intervals are
  half-open [valid_from, valid_to).

Known limitations:
- `lookup` expectations only cover objects that appear in the scenario's tuples.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from secureaccess.oracle import Namespace, RelationTuple
from secureaccess.seed import SEED_TUPLES

T0 = datetime(2026, 1, 1, tzinfo=UTC)
TB, T1, T2, T3, T4 = (T0 + timedelta(days=d) for d in (-1, 1, 2, 3, 4))

# --- the namespace of CLAUDE.md 4.2, transcribed by hand ------------------------

_REL = [("group", "member")] + [
    (t, r) for t in ("folder", "document") for r in ("owner", "editor", "viewer", "parent")
]
_RW: list[tuple[str, str, str, str | None, str | None, str | None]] = [("group", "member", "this", None, None, None)]
for _t in ("folder", "document"):
    _RW += [
        (_t, "owner", "this", None, None, None),
        (_t, "editor", "this", None, None, None),
        (_t, "editor", "computed_userset", "owner", None, None),
        (_t, "viewer", "this", None, None, None),
        (_t, "viewer", "computed_userset", "editor", None, None),
        (_t, "viewer", "tuple_to_userset", None, "parent", "viewer"),
        (_t, "parent", "this", None, None, None),
    ]
SPEC_NAMESPACE = Namespace.from_rows(_REL, _RW)


# --- scenario data model ---------------------------------------------------------

@dataclass(frozen=True)
class CheckCase:
    user: int
    relation: str
    object_type: str
    object_id: int
    expected: bool
    at: datetime | None = None
    depth: int | None = None  # expected min_depth when given (only for expected=True)


@dataclass(frozen=True)
class ExpandCase:
    relation: str
    object_type: str
    object_id: int
    expected: frozenset[int]
    at: datetime | None = None


@dataclass(frozen=True)
class LookupCase:
    user: int
    relation: str
    object_type: str
    expected: frozenset[int]
    at: datetime | None = None


@dataclass(frozen=True)
class Scenario:
    name: str
    description: str
    tuples: tuple[RelationTuple, ...]
    checks: tuple[CheckCase, ...]
    expands: tuple[ExpandCase, ...] = field(default=())
    lookups: tuple[LookupCase, ...] = field(default=())


def tup(obj: tuple[str, int], relation: str, subj: tuple[str, int], subject_relation: str | None = None,
        frm: datetime = T0, to: datetime | None = None) -> RelationTuple:
    """Shorthand: tup(("document", 40), "viewer", ("group", 10), "member")."""
    return RelationTuple(obj[0], obj[1], relation, subj[0], subj[1], subject_relation, frm, to)


def U(i: int) -> tuple[str, int]: return ("user", i)
def G(i: int) -> tuple[str, int]: return ("group", i)
def F(i: int) -> tuple[str, int]: return ("folder", i)
def D(i: int) -> tuple[str, int]: return ("document", i)


def fs(*ids: int) -> frozenset[int]:
    return frozenset(ids)


# --- 1. seed graph ------------------------------------------------------------------

SEED_IDS: dict[tuple[str, str], int] = {
    ("user", "Gaurav"): 1, ("user", "Rahul"): 2, ("user", "Priya"): 3,
    ("group", "engineering"): 4, ("group", "hr"): 5,
    ("folder", "Project Alpha"): 6, ("folder", "Project Beta"): 7,
    ("document", "Document 101"): 8, ("document", "Document 102"): 9,
}
GAURAV, RAHUL, PRIYA, ENG, HR, ALPHA, BETA, DOC101, DOC102 = range(1, 10)

SEED = Scenario(
    name="seed",
    description="Prototype graph: Gaurav, Rahul in engineering; Priya in hr; engineering views Alpha; "
                "Gaurav owns Alpha; hr views Beta; Doc 101 in Alpha, Doc 102 in Beta.",
    tuples=tuple(
        tup((t.object_type, SEED_IDS[(t.object_type, t.object_name)]), t.relation,
            (t.subject_type, SEED_IDS[(t.subject_type, t.subject_name)]), t.subject_relation)
        for t in SEED_TUPLES
    ),
    checks=(
        CheckCase(GAURAV, "viewer", "document", DOC101, True, depth=2),   # Alpha owner -> viewer, then parent
        CheckCase(RAHUL, "viewer", "document", DOC101, True, depth=3),    # parent -> Alpha viewer -> eng member
        CheckCase(PRIYA, "viewer", "document", DOC101, False),
        CheckCase(PRIYA, "viewer", "document", DOC102, True, depth=3),
        CheckCase(GAURAV, "viewer", "document", DOC102, False),
        CheckCase(RAHUL, "viewer", "document", DOC102, False),
        CheckCase(GAURAV, "editor", "document", DOC101, False),          # only viewer inherits via parent
        CheckCase(GAURAV, "owner", "folder", ALPHA, True, depth=1),
        CheckCase(GAURAV, "editor", "folder", ALPHA, True, depth=1),     # owner implies editor
        CheckCase(RAHUL, "editor", "folder", ALPHA, False),
        CheckCase(RAHUL, "viewer", "folder", ALPHA, True, depth=2),
        CheckCase(PRIYA, "viewer", "folder", ALPHA, False),
        CheckCase(GAURAV, "member", "group", ENG, True, depth=1),
        CheckCase(PRIYA, "member", "group", ENG, False),
        CheckCase(GAURAV, "viewer", "document", DOC101, False, at=TB),   # before the seed existed
        CheckCase(GAURAV, "viewer", "document", DOC101, True, at=T0),
    ),
    expands=(
        ExpandCase("viewer", "document", DOC101, fs(GAURAV, RAHUL)),
        ExpandCase("viewer", "document", DOC102, fs(PRIYA)),
        ExpandCase("owner", "folder", ALPHA, fs(GAURAV)),
        ExpandCase("editor", "document", DOC101, fs()),
        ExpandCase("member", "group", ENG, fs(GAURAV, RAHUL)),
    ),
    lookups=(
        LookupCase(GAURAV, "viewer", "document", fs(DOC101)),
        LookupCase(PRIYA, "viewer", "document", fs(DOC102)),
        LookupCase(GAURAV, "viewer", "folder", fs(ALPHA)),
        LookupCase(RAHUL, "editor", "document", fs()),
    ),
)

# --- 2. nested groups -------------------------------------------------------------
# inner(10) is inside mid(11), which is inside outer(12). alice=1 in inner,
# bob=2 in mid, carol=3 in outer, dave=4 in nothing. outer views document 40.

NESTED_GROUPS = Scenario(
    name="nested_groups",
    description="Three-level group nesting; membership flows inward-to-outward only.",
    tuples=(
        tup(G(10), "member", U(1)),
        tup(G(11), "member", U(2)),
        tup(G(12), "member", U(3)),
        tup(G(11), "member", G(10), "member"),
        tup(G(12), "member", G(11), "member"),
        tup(D(40), "viewer", G(12), "member"),
    ),
    checks=(
        CheckCase(1, "viewer", "document", 40, True, depth=4),
        CheckCase(2, "viewer", "document", 40, True, depth=3),
        CheckCase(3, "viewer", "document", 40, True, depth=2),
        CheckCase(4, "viewer", "document", 40, False),
        CheckCase(1, "member", "group", 12, True, depth=3),
        CheckCase(3, "member", "group", 10, False),   # outer members are not inner members
        CheckCase(2, "member", "group", 10, False),
        CheckCase(1, "member", "group", 11, True, depth=2),
    ),
    expands=(
        ExpandCase("viewer", "document", 40, fs(1, 2, 3)),
        ExpandCase("member", "group", 11, fs(1, 2)),
        ExpandCase("member", "group", 10, fs(1)),
    ),
    lookups=(LookupCase(1, "viewer", "document", fs(40)), LookupCase(4, "viewer", "document", fs())),
)

# --- 3. nested folders ------------------------------------------------------------
# root 30 <- 31 <- 32 <- document 40. user1 views 30, user2 views 31,
# user3 edits 32, user4 views only document 40.

NESTED_FOLDERS = Scenario(
    name="nested_folders",
    description="Three-level folder chain; viewer inherits downward through parent.",
    tuples=(
        tup(F(31), "parent", F(30)),
        tup(F(32), "parent", F(31)),
        tup(D(40), "parent", F(32)),
        tup(F(30), "viewer", U(1)),
        tup(F(31), "viewer", U(2)),
        tup(F(32), "editor", U(3)),
        tup(D(40), "viewer", U(4)),
    ),
    checks=(
        CheckCase(1, "viewer", "document", 40, True, depth=4),
        CheckCase(2, "viewer", "document", 40, True, depth=3),
        CheckCase(3, "viewer", "document", 40, True, depth=2),
        CheckCase(4, "viewer", "document", 40, True, depth=1),
        CheckCase(1, "viewer", "folder", 31, True, depth=2),
        CheckCase(3, "viewer", "folder", 31, False),   # inheritance is downward only
        CheckCase(4, "viewer", "folder", 32, False),
        CheckCase(2, "viewer", "folder", 30, False),
        CheckCase(1, "viewer", "folder", 30, True, depth=1),
        CheckCase(3, "editor", "document", 40, False),  # editor does not inherit
        CheckCase(3, "editor", "folder", 32, True, depth=1),
    ),
    expands=(
        ExpandCase("viewer", "document", 40, fs(1, 2, 3, 4)),
        ExpandCase("viewer", "folder", 32, fs(1, 2, 3)),
        ExpandCase("viewer", "folder", 30, fs(1)),
    ),
    lookups=(
        LookupCase(1, "viewer", "folder", fs(30, 31, 32)),
        LookupCase(2, "viewer", "folder", fs(31, 32)),
        LookupCase(1, "viewer", "document", fs(40)),
        LookupCase(3, "editor", "document", fs()),
    ),
)

# --- 4. group cycle -----------------------------------------------------------------
# A(10) contains B(11)#member and B contains A#member. user1 in A, user2 in B,
# user3 in neither. Group 12 contains itself and nobody else. A views folder 30.

GROUP_CYCLE = Scenario(
    name="group_cycle",
    description="Two groups containing each other, plus a self-containing empty group.",
    tuples=(
        tup(G(10), "member", G(11), "member"),
        tup(G(11), "member", G(10), "member"),
        tup(G(10), "member", U(1)),
        tup(G(11), "member", U(2)),
        tup(G(12), "member", G(12), "member"),
        tup(F(30), "viewer", G(10), "member"),
    ),
    checks=(
        CheckCase(1, "member", "group", 10, True, depth=1),
        CheckCase(2, "member", "group", 10, True, depth=2),
        CheckCase(1, "member", "group", 11, True, depth=2),
        CheckCase(2, "member", "group", 11, True, depth=1),
        CheckCase(3, "member", "group", 10, False),
        CheckCase(1, "member", "group", 12, False),
        CheckCase(1, "viewer", "folder", 30, True, depth=2),
        CheckCase(2, "viewer", "folder", 30, True, depth=3),
        CheckCase(3, "viewer", "folder", 30, False),
    ),
    expands=(
        ExpandCase("member", "group", 10, fs(1, 2)),
        ExpandCase("member", "group", 11, fs(1, 2)),
        ExpandCase("member", "group", 12, fs()),
        ExpandCase("viewer", "folder", 30, fs(1, 2)),
    ),
    lookups=(LookupCase(2, "viewer", "folder", fs(30)), LookupCase(3, "viewer", "folder", fs())),
)

# --- 5. folder cycle ----------------------------------------------------------------
# 30 and 31 are each other's parent. user1 views 30. document 40 is in 31.
# user2 views only document 40.

FOLDER_CYCLE = Scenario(
    name="folder_cycle",
    description="Two folders that are each other's parent.",
    tuples=(
        tup(F(30), "parent", F(31)),
        tup(F(31), "parent", F(30)),
        tup(F(30), "viewer", U(1)),
        tup(D(40), "parent", F(31)),
        tup(D(40), "viewer", U(2)),
    ),
    checks=(
        CheckCase(1, "viewer", "folder", 30, True, depth=1),
        CheckCase(1, "viewer", "folder", 31, True, depth=2),
        CheckCase(1, "viewer", "document", 40, True, depth=3),
        CheckCase(2, "viewer", "document", 40, True, depth=1),
        CheckCase(2, "viewer", "folder", 30, False),
        CheckCase(3, "viewer", "folder", 31, False),
    ),
    expands=(
        ExpandCase("viewer", "folder", 31, fs(1)),
        ExpandCase("viewer", "document", 40, fs(1, 2)),
    ),
    lookups=(LookupCase(1, "viewer", "folder", fs(30, 31)), LookupCase(2, "viewer", "folder", fs())),
)

# --- 6. diamond ---------------------------------------------------------------------
# Groups: 12 contains 10#member and 11#member. user1 in 10 and 11, user2 in 10,
# user3 in 11. Folder 30 is viewed by 12#member AND directly by 10#member.
# Folder 31 is inside 30. Document 40 has TWO parents: 30 and 31.
# user4 views only folder 31. user5 has nothing.

DIAMOND = Scenario(
    name="diamond",
    description="Multiple paths through groups and a document with two parent folders.",
    tuples=(
        tup(G(10), "member", U(1)),
        tup(G(11), "member", U(1)),
        tup(G(10), "member", U(2)),
        tup(G(11), "member", U(3)),
        tup(G(12), "member", G(10), "member"),
        tup(G(12), "member", G(11), "member"),
        tup(F(30), "viewer", G(12), "member"),
        tup(F(30), "viewer", G(10), "member"),
        tup(F(31), "parent", F(30)),
        tup(D(40), "parent", F(30)),
        tup(D(40), "parent", F(31)),
        tup(F(31), "viewer", U(4)),
    ),
    checks=(
        CheckCase(1, "viewer", "document", 40, True, depth=3),   # 40 -> 30 -> 10#member -> user1
        CheckCase(2, "viewer", "document", 40, True, depth=3),
        CheckCase(3, "viewer", "document", 40, True, depth=4),   # 40 -> 30 -> 12 -> 11 -> user3
        CheckCase(4, "viewer", "document", 40, True, depth=2),   # 40 -> 31 -> user4
        CheckCase(5, "viewer", "document", 40, False),
        CheckCase(4, "viewer", "folder", 30, False),
        CheckCase(3, "viewer", "folder", 31, True, depth=4),     # 31 -> 30 -> 12 -> 11 -> user3
        CheckCase(1, "member", "group", 12, True, depth=2),
    ),
    expands=(
        ExpandCase("viewer", "document", 40, fs(1, 2, 3, 4)),
        ExpandCase("viewer", "folder", 30, fs(1, 2, 3)),
        ExpandCase("viewer", "folder", 31, fs(1, 2, 3, 4)),
        ExpandCase("member", "group", 12, fs(1, 2, 3)),
    ),
    lookups=(
        LookupCase(4, "viewer", "document", fs(40)),
        LookupCase(4, "viewer", "folder", fs(31)),
        LookupCase(1, "viewer", "folder", fs(30, 31)),
        LookupCase(5, "viewer", "folder", fs()),
    ),
)

# --- 7. direct user grants ----------------------------------------------------------

DIRECT_GRANTS = Scenario(
    name="direct_grants",
    description="Users granted viewer/editor/owner directly on a document.",
    tuples=(
        tup(D(40), "viewer", U(1)),
        tup(D(40), "editor", U(2)),
        tup(D(40), "owner", U(3)),
        tup(D(41), "viewer", U(2)),
    ),
    checks=(
        CheckCase(1, "viewer", "document", 40, True, depth=1),
        CheckCase(2, "viewer", "document", 40, True, depth=1),
        CheckCase(3, "viewer", "document", 40, True, depth=1),
        CheckCase(4, "viewer", "document", 40, False),
        CheckCase(1, "editor", "document", 40, False),
        CheckCase(2, "editor", "document", 40, True, depth=1),
        CheckCase(3, "editor", "document", 40, True, depth=1),
        CheckCase(2, "owner", "document", 40, False),
        CheckCase(3, "owner", "document", 40, True, depth=1),
        CheckCase(1, "viewer", "document", 41, False),
    ),
    expands=(
        ExpandCase("viewer", "document", 40, fs(1, 2, 3)),
        ExpandCase("editor", "document", 40, fs(2, 3)),
        ExpandCase("owner", "document", 40, fs(3)),
    ),
    lookups=(
        LookupCase(1, "viewer", "document", fs(40)),
        LookupCase(2, "viewer", "document", fs(40, 41)),
        LookupCase(2, "editor", "document", fs(40)),
    ),
)

# --- 8. editor implies viewer -------------------------------------------------------

IMPLICATION = Scenario(
    name="editor_implies_viewer",
    description="owner => editor => viewer on the same object; not the reverse; not inherited for editor.",
    tuples=(
        tup(F(30), "editor", U(1)),
        tup(F(30), "owner", U(2)),
        tup(F(30), "viewer", U(3)),
        tup(D(40), "parent", F(30)),
    ),
    checks=(
        CheckCase(1, "viewer", "folder", 30, True, depth=1),
        CheckCase(2, "viewer", "folder", 30, True, depth=1),
        CheckCase(3, "viewer", "folder", 30, True, depth=1),
        CheckCase(1, "editor", "folder", 30, True, depth=1),
        CheckCase(2, "editor", "folder", 30, True, depth=1),
        CheckCase(3, "editor", "folder", 30, False),     # viewer does not imply editor
        CheckCase(1, "owner", "folder", 30, False),      # editor does not imply owner
        CheckCase(2, "owner", "folder", 30, True, depth=1),
        CheckCase(1, "viewer", "document", 40, True, depth=2),
        CheckCase(2, "viewer", "document", 40, True, depth=2),
        CheckCase(1, "editor", "document", 40, False),   # editor is not inherited through parent
        CheckCase(2, "owner", "document", 40, False),
    ),
    expands=(
        ExpandCase("viewer", "folder", 30, fs(1, 2, 3)),
        ExpandCase("editor", "folder", 30, fs(1, 2)),
        ExpandCase("viewer", "document", 40, fs(1, 2, 3)),
        ExpandCase("editor", "document", 40, fs()),
    ),
)

# --- 9. revoke one of two paths -----------------------------------------------------
# user1 views folder 30 directly [T0, T2) and via group 10 (active). Doc 40 in 30.

REVOKE_ONE_PATH = Scenario(
    name="revoke_one_of_two_paths",
    description="Direct grant revoked at T2; group path remains, so access remains.",
    tuples=(
        tup(F(30), "viewer", U(1), frm=T0, to=T2),
        tup(G(10), "member", U(1)),
        tup(F(30), "viewer", G(10), "member"),
        tup(D(40), "parent", F(30)),
    ),
    checks=(
        CheckCase(1, "viewer", "folder", 30, True, depth=2),            # current: via group only
        CheckCase(1, "viewer", "document", 40, True, depth=3),
        CheckCase(1, "viewer", "folder", 30, True, at=T1, depth=1),     # before revocation: direct
        CheckCase(1, "viewer", "folder", 30, True, at=T3, depth=2),
    ),
    expands=(ExpandCase("viewer", "folder", 30, fs(1)),),
    lookups=(LookupCase(1, "viewer", "document", fs(40)),),
)

# --- 10. revoke the last path ------------------------------------------------------
# Direct grant [T0, T2); membership in group 10 [T0, T3); group grant active.

REVOKE_LAST_PATH = Scenario(
    name="revoke_last_path",
    description="Direct grant revoked at T2, membership revoked at T3: access ends at T3.",
    tuples=(
        tup(F(30), "viewer", U(1), frm=T0, to=T2),
        tup(G(10), "member", U(1), frm=T0, to=T3),
        tup(F(30), "viewer", G(10), "member"),
        tup(D(40), "parent", F(30)),
    ),
    checks=(
        CheckCase(1, "viewer", "folder", 30, False),                    # current
        CheckCase(1, "viewer", "document", 40, False),
        CheckCase(1, "viewer", "folder", 30, False, at=TB),             # before any grant
        CheckCase(1, "viewer", "folder", 30, True, at=T1, depth=1),     # both paths
        CheckCase(1, "viewer", "folder", 30, True, at=T2, depth=2),     # direct ended; group path left
        CheckCase(1, "viewer", "document", 40, True, at=T2, depth=3),
        CheckCase(1, "viewer", "folder", 30, False, at=T3),             # membership ended exactly at T3
        CheckCase(1, "viewer", "document", 40, False, at=T4),
    ),
    expands=(
        ExpandCase("viewer", "folder", 30, fs()),
        ExpandCase("viewer", "folder", 30, fs(1), at=T1),
    ),
    lookups=(
        LookupCase(1, "viewer", "document", fs()),
        LookupCase(1, "viewer", "document", fs(40), at=T2),
    ),
)

# --- 11. historical checks, interval boundaries, re-grant, move ---------------------
# user1 views doc 40 over [T0, T1) and again over [T2, open).
# user2 views doc 40 over [T1, T3).
# Doc 41 moves from folder 30 to folder 31 at T2; user3 views 30, user4 views 31.

HISTORY = Scenario(
    name="historical_and_boundaries",
    description="Half-open intervals, re-grant after revocation, and a gap-free move.",
    tuples=(
        tup(D(40), "viewer", U(1), frm=T0, to=T1),
        tup(D(40), "viewer", U(1), frm=T2),
        tup(D(40), "viewer", U(2), frm=T1, to=T3),
        tup(D(41), "parent", F(30), frm=T0, to=T2),
        tup(D(41), "parent", F(31), frm=T2),
        tup(F(30), "viewer", U(3)),
        tup(F(31), "viewer", U(4)),
    ),
    checks=(
        CheckCase(1, "viewer", "document", 40, False, at=TB),
        CheckCase(1, "viewer", "document", 40, True, at=T0, depth=1),   # valid_from is inclusive
        CheckCase(1, "viewer", "document", 40, False, at=T1),           # valid_to is exclusive
        CheckCase(1, "viewer", "document", 40, True, at=T2, depth=1),   # re-granted
        CheckCase(1, "viewer", "document", 40, True),
        CheckCase(2, "viewer", "document", 40, False, at=T0),
        CheckCase(2, "viewer", "document", 40, True, at=T1, depth=1),
        CheckCase(2, "viewer", "document", 40, True, at=T2, depth=1),
        CheckCase(2, "viewer", "document", 40, False, at=T3),
        CheckCase(2, "viewer", "document", 40, False),                  # current: revoked
        CheckCase(3, "viewer", "document", 41, True, at=T1, depth=2),   # before the move
        CheckCase(4, "viewer", "document", 41, False, at=T1),
        CheckCase(3, "viewer", "document", 41, False, at=T2),           # after the move
        CheckCase(4, "viewer", "document", 41, True, at=T2, depth=2),
        CheckCase(3, "viewer", "document", 41, False),
        CheckCase(4, "viewer", "document", 41, True, depth=2),
    ),
    expands=(
        ExpandCase("viewer", "document", 40, fs(1)),
        ExpandCase("viewer", "document", 40, fs(2), at=T1),
        ExpandCase("viewer", "document", 40, fs(1, 2), at=T2),
        ExpandCase("viewer", "document", 41, fs(3), at=T1),
        ExpandCase("viewer", "document", 41, fs(4)),
    ),
    lookups=(
        LookupCase(3, "viewer", "document", fs(41), at=T1),
        LookupCase(3, "viewer", "document", fs()),
        LookupCase(2, "viewer", "document", fs(40), at=T1),
    ),
)

# --- 12. tuples the schema accepts but that grant nothing ---------------------------
# The schema has no per-relation subject-type restrictions (proposal A1 not
# adopted), so these FK-valid tuples are possible. Fixed semantics:
#   * a user as a parent:            TTU target relation user#viewer undefined -> nothing
#   * a bare folder as a viewer:     not a user -> nothing
#   * a userset as a parent:         TTU ignores tuples with subject_relation -> nothing
#   * a bare group as a member:      not a user -> nothing

ODD_TUPLES = Scenario(
    name="fk_valid_but_meaningless",
    description="Tuples accepted by the schema that must not grant access.",
    tuples=(
        tup(D(40), "parent", U(1)),
        tup(F(30), "viewer", U(2)),
        tup(F(31), "viewer", F(30)),
        tup(D(41), "parent", F(30), "viewer"),
        tup(G(10), "member", U(3)),
        tup(G(11), "member", G(10)),
        tup(D(42), "viewer", G(11), "member"),
    ),
    checks=(
        CheckCase(1, "viewer", "document", 40, False),
        CheckCase(2, "viewer", "folder", 31, False),
        CheckCase(2, "viewer", "document", 41, False),
        CheckCase(3, "member", "group", 11, False),
        CheckCase(3, "viewer", "document", 42, False),
        CheckCase(2, "viewer", "folder", 30, True, depth=1),   # the ordinary grant still works
    ),
    expands=(
        ExpandCase("viewer", "folder", 31, fs()),
        ExpandCase("viewer", "document", 41, fs()),
        ExpandCase("member", "group", 11, fs()),
    ),
)

SCENARIOS: tuple[Scenario, ...] = (
    SEED, NESTED_GROUPS, NESTED_FOLDERS, GROUP_CYCLE, FOLDER_CYCLE, DIAMOND,
    DIRECT_GRANTS, IMPLICATION, REVOKE_ONE_PATH, REVOKE_LAST_PATH, HISTORY, ODD_TUPLES,
)
