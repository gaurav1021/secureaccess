"""Phase 7 harness additions: oracle labels for checks that run while a write is pending
(mixed workload), measured progress of a build cancelled by its cap, the approved
profile, and the stop-the-run scan for oracle mismatches and errors.
"""

from __future__ import annotations

import csv
import gzip
import random
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from hypothesis import given, settings
from hypothesis import strategies as st

from fixtures.handbuilt import SPEC_NAMESPACE
from secureaccess import benchmark
from secureaccess.db import connect
from secureaccess.generator import generate
from secureaccess.oracle import Oracle, RelationTuple
from secureaccess.workload import CheckOp, build_checks, build_writes, oracle_after, pending_label
from test_oracle_fixpoint import DOCS, FOLDERS, GROUPS, USERS, relation_tuple

EPOCH = datetime(2000, 1, 1, tzinfo=UTC)


def _key(t: RelationTuple) -> tuple[object, ...]:
    return (t.object_type, t.object_id, t.relation, t.subject_type, t.subject_id, t.subject_relation)


@settings(max_examples=150, deadline=None)
@given(st.lists(relation_tuple(), max_size=25), st.lists(relation_tuple(), max_size=4), st.data())
def test_with_changes_equals_a_rebuilt_oracle(base: list[RelationTuple], extra: list[RelationTuple],
                                              data: st.DataObject) -> None:
    base_oracle = Oracle(SPEC_NAMESPACE, base)
    active = sorted({_key(t) for t in base if t.valid_to is None}, key=repr)
    removed = data.draw(st.lists(st.sampled_from(active), max_size=3, unique=True)) if active else []
    added = [RelationTuple(*_key(t), valid_from=EPOCH) for t in extra if _key(t) not in set(active)]
    view = base_oracle.with_changes(added=added, removed=removed)   # type: ignore[arg-type]
    current = {k for k in active if k not in set(removed)} | {_key(t) for t in added}
    fresh = Oracle(SPEC_NAMESPACE, [RelationTuple(*k, valid_from=EPOCH) for k in current])  # type: ignore[arg-type]
    for (otype, rel) in SPEC_NAMESPACE.relations:
        for oid in {"group": GROUPS, "folder": FOLDERS, "document": DOCS}[otype]:
            for u in USERS:
                assert view.check(u, rel, otype, oid) == fresh.check(u, rel, otype, oid)
    # the base oracle is unchanged
    assert all(base_oracle.check(u, "viewer", "document", d) == Oracle(SPEC_NAMESPACE, base).check(u, "viewer", "document", d)
               for u in USERS for d in DOCS)


def _apply(model: set[tuple], m) -> None:  # type: ignore[no-untyped-def, type-arg]
    if m.method == "grant":
        model.add(m.args)
    elif m.method == "revoke":
        model.discard(m.args)
    elif m.method in ("add_member", "remove_member"):
        t = ("group", m.args[0], "member", m.args[1], m.args[2], m.args[3])
        model.add(t) if m.method == "add_member" else model.discard(t)
    else:
        otype, oid, new = m.args
        for t in [t for t in model if t[:3] == (otype, oid, "parent")]:
            model.discard(t)
        model.add((otype, oid, "parent", "folder", new, None))


def test_pending_labels_match_an_oracle_of_the_changed_graph() -> None:
    for shape in ("cyclic", "diamond_heavy"):
        g = generate(shape, "S")
        base = Oracle(SPEC_NAMESPACE, [RelationTuple(*t, valid_from=EPOCH) for t in g.tuples])
        rng = random.Random(11)
        checks = build_checks(g, base, 60, rng)
        changed_any = 0
        for w in build_writes(g, 3, rng):
            model = set(g.tuples)
            _apply(model, w.do)
            fresh = Oracle(SPEC_NAMESPACE, [RelationTuple(*t, valid_from=EPOCH) for t in model])
            view = oracle_after(base, w.do)
            # plus checks aimed at the write itself, whose answers the write is likely to change
            if w.do.method in ("grant", "revoke"):
                otype, oid, rel, stype, sid, _ = w.do.args
                users = [sid] if stype == "user" else sorted(base.expand("member", "group", sid))[:5]
                targeted = [(u, "viewer", otype, oid) for u in users]
            elif w.do.method in ("add_member", "remove_member"):
                targeted = [(w.do.args[2], "member", "group", w.do.args[0])]
            else:
                otype, oid, new = w.do.args
                targeted = [(u, "viewer", otype, oid) for u in sorted(base.expand("viewer", "folder", new))[:5]]
            extra = [CheckOp(u, rel, otype, oid, base.check(u, rel, otype, oid), None) for u, rel, otype, oid in targeted]
            for c in checks + extra:
                want = fresh.check(c.user_id, c.relation, c.object_type, c.object_id)
                assert pending_label(view, w.do, c) == want, (shape, w, c)
                changed_any += want != c.expected
        assert changed_any > 0, shape                     # some pending writes do change answers


def test_full_profile_matches_the_approved_plan() -> None:
    full = benchmark.PROFILES["full"]
    s, m, l, xl = (full.for_scale(x) for x in ("S", "M", "L", "XL"))
    assert [p.checks for p in (s, m, l, xl)] == [5000, 5000, 5000, 1000]
    assert all(p.reps == 3 and p.warmup == 500 and p.statement_timeout_s == 30 for p in (s, m, l, xl))
    assert [(p.lookups, p.expands) for p in (s, m, l, xl)] == [(500, 500), (500, 500), (100, 100), (50, 25)]
    assert [p.writes_per_type for p in (s, m, l, xl)] == [100, 100, 100, 25]
    assert [p.mixed_ops for p in (s, m, l, xl)] == [2002, 2002, 2002, 1002]
    assert [p.config_time_cap_s for p in (s, m, l, xl)] == [3600, 4 * 3600, 10 * 3600, 8 * 3600]
    assert [p.build_time_cap_s for p in (s, m, l, xl)] == [1800, 3600, 9000, 9000]
    assert [p.disk_cap_gb for p in (s, m, l, xl)] == [10, 20, 40, 60]
    assert all(p.verify_max_build_s == 1800 for p in (s, m, l, xl))
    reduced = {("L", "cyclic", "rebac_closure"), ("XL", "deep_narrow", "rebac_closure"),
               ("XL", "diamond_heavy", "rebac_closure"), ("XL", "cyclic", "rebac_closure"), ("XL", "cyclic", "rbac")}
    for scale, p in zip(("S", "M", "L", "XL"), (s, m, l, xl)):
        for shape in ("shallow_wide", "deep_narrow", "cyclic", "diamond_heavy"):
            for strategy in ("rebac_closure", "rbac"):
                cap = p.build_cap_s(shape, strategy)
                assert cap == (1800 if (scale, shape, strategy) in reduced else p.build_time_cap_s)
                assert p.build_timeout_s >= cap          # the statement timeout never undercuts the cap


def test_insert_counts_include_rolled_back_and_cancelled_inserts(seed_ids: dict) -> None:
    with connect("dev", autocommit=True) as conn:
        conn.execute("CREATE TEMP TABLE p7_probe (x bigint)")
        before = benchmark.insert_counts(conn)
        assert before.get("pg_temp.p7_probe") == 0
        with conn.transaction(force_rollback=True):
            conn.execute("INSERT INTO pg_temp.p7_probe SELECT g FROM generate_series(1, 1234) AS g")
        mid = benchmark.insert_counts(conn)
        assert mid["pg_temp.p7_probe"] - before["pg_temp.p7_probe"] == 1234
        conn.execute("SET statement_timeout = '300ms'")
        try:
            conn.execute("INSERT INTO pg_temp.p7_probe SELECT a FROM generate_series(1, 100000) AS a, "
                             "generate_series(1, 100000) AS b")   # streams rows (a nested loop)
        except psycopg.errors.QueryCanceled:
            pass
        conn.execute("SET statement_timeout = 0")
        after = benchmark.insert_counts(conn)
        assert after["pg_temp.p7_probe"] - mid["pg_temp.p7_probe"] > 0
        assert conn.execute("SELECT count(*) FROM pg_temp.p7_probe").fetchone() == (0,)
        assert any(k.startswith("rebac_closure.") for k in after) and any(k.startswith("rbac.") for k in after)


def _gz(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with gzip.open(path, "wt", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def test_config_problems_stop_on_mismatch_error_or_failed_verify(tmp_path: Path) -> None:
    _gz(tmp_path / "reads.csv.gz", ["correct", "status"], [["True", "ok"], ["", "timeout"], ["", "depth_limit"]])
    _gz(tmp_path / "mixed.csv.gz", ["correct", "status"], [["True", "ok"], ["", "cap_exceeded"]])
    (tmp_path / "verify.csv").write_text("scale,shape,check,status,detail\nS,x,rbac_diff_empty,skipped,slow\n")
    assert benchmark.config_problems(tmp_path) == []          # timeouts, caps, skips are results
    _gz(tmp_path / "mixed.csv.gz", ["correct", "status"], [["False", "ok"]])
    _gz(tmp_path / "writes.csv.gz", ["status"], [["error"]])
    (tmp_path / "verify.csv").write_text("scale,shape,check,status,detail\nS,x,rbac_diff_empty,FAILED,3 differences\n")
    problems = benchmark.config_problems(tmp_path)
    assert len(problems) == 3 and "disagree" in problems[0] and "error" in problems[1] and "FAILED" in problems[2]


class _SlowOnce:
    """Fake adapter: its undo method sleeps longer than the session timeout the first time only."""

    def __init__(self, conn: psycopg.Connection) -> None:
        self.conn, self.calls = conn, 0

    def slow_undo(self) -> None:
        self.calls += 1
        self.conn.execute("SELECT pg_sleep(%s)", (0.5 if self.calls == 1 else 0.0,))


def test_undo_retry_restores_the_session_statement_timeout() -> None:
    """Regression (Phase 8 finding): the retry used RESET, which restores the server default (no
    timeout) instead of the session's own statement_timeout."""
    from secureaccess.workload import Mutation, WriteOp
    with connect("dev", autocommit=True) as conn:
        conn.execute("SET statement_timeout = '200ms'")
        adapter = _SlowOnce(conn)
        w = WriteOp("test", Mutation("slow_undo", ()), Mutation("slow_undo", ()))
        out, label = benchmark._undo(adapter, conn, w)
        assert out.status == "ok" and label == "undo_retry_after_timeout" and adapter.calls == 2
        assert conn.execute("SHOW statement_timeout").fetchone() == ("200ms",)
