"""Summary tables (Markdown) and figures (PNG) from the harness's raw CSVs only (CLAUDE.md 5).

Purpose: turn <results>/raw/<scale>_<shape>/*.csv[.gz] (written by benchmark.py) into
    <results>/tables/*.md   and   <results>/figures/*.png
Every number in a table is computed here from the raw files; nothing is typed in.

Statistics:
    latency percentiles  p50 / p95 / p99 over all repetitions (numpy "linear" method);
    spread               min-max over repetitions of the per-repetition p50 (and p95);
    statuses             operations with status other than ok (timeout, depth_limit,
                         error, infeasible) are counted, never dropped silently, and
                         excluded from latency percentiles.
Mixed workloads: total client-side time of each 2002-operation sequence, the per-ratio
ranking of strategies, and whether the ranking changes between ratios (crossover).

Usage:  python -m secureaccess.analysis [--results-dir] <results-directory>   (default results/)

Known limitations:
- Percentiles of a strategy whose operations partly timed out describe only the
  completed operations; the status counts show how many did not complete.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterable
from pathlib import Path

import matplotlib

matplotlib.use("Agg")                     # files only, no display
import matplotlib.pyplot as plt          # noqa: E402
import numpy as np                        # noqa: E402
import pandas as pd                       # noqa: E402

STRATEGY_ORDER = ["rebac_cte", "rebac_closure", "rbac"]
STRATEGY_LABEL = {"rebac_cte": "A: recursive CTE", "rebac_closure": "B: closure", "rbac": "C: RBAC"}
SCALE_ORDER = ["S", "M", "L", "XL"]
SHAPE_ORDER = ["shallow_wide", "deep_narrow", "cyclic", "diamond_heavy"]


# --- loading ------------------------------------------------------------------------

def _read(cfg_dir: Path, name: str) -> pd.DataFrame | None:
    for candidate in (cfg_dir / f"{name}.csv.gz", cfg_dir / f"{name}.csv"):
        if candidate.exists():
            return pd.read_csv(candidate)
    return None


def load_all(results: Path, name: str) -> pd.DataFrame:
    """Concatenate one raw file across every configuration directory."""
    frames = [df for d in sorted((results / "raw").iterdir()) if d.is_dir() and (df := _read(d, name)) is not None]
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    if "scale" in df:
        df["scale"] = pd.Categorical(df["scale"], [s for s in SCALE_ORDER if s in set(df["scale"])], ordered=True)
    if "shape" in df:
        df["shape"] = pd.Categorical(df["shape"], [s for s in SHAPE_ORDER if s in set(df["shape"])], ordered=True)
    if "strategy" in df:
        df["strategy"] = pd.Categorical(df["strategy"], [s for s in STRATEGY_ORDER if s in set(df["strategy"])],
                                        ordered=True)
    if "latency_ns" in df:
        df["ms"] = df["latency_ns"] / 1e6
    return df


# --- formatting --------------------------------------------------------------------

def _fmt(v: object) -> str:
    if v is pd.NA or v is None:
        return ""
    if isinstance(v, (int, np.integer)) and not isinstance(v, bool):
        return f"{int(v):,}"
    if isinstance(v, float):
        if np.isnan(v):
            return ""
        return f"{v:,.3f}" if abs(v) < 10 else f"{v:,.1f}" if abs(v) < 1000 else f"{v:,.0f}"
    return str(v)


def markdown(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(_fmt(v) for v in row) + " |")
    return "\n".join(lines) + "\n"


def write_table(out: Path, name: str, title: str, notes: Iterable[str], df: pd.DataFrame) -> None:
    text = f"# {title}\n\n" + "".join(f"{n}\n" for n in notes) + ("\n" if notes else "") + markdown(df)
    (out / f"{name}.md").write_text(text, encoding="utf-8")


def pct(series: pd.Series, q: float) -> float:
    return float(np.percentile(series, q)) if len(series) else float("nan")


# --- tables --------------------------------------------------------------------------

def latency_summary(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """p50/p95/p99 over all repetitions + spread of per-repetition p50/p95 + status counts."""
    rows = []
    for key, g in df.groupby(keys, observed=True):
        ok = g[g.status == "ok"]
        per_rep = ok.groupby("rep").ms if "rep" in ok else None
        rep_p50 = per_rep.median() if per_rep is not None else pd.Series(dtype=float)
        rep_p95 = per_rep.quantile(0.95) if per_rep is not None else pd.Series(dtype=float)
        row = dict(zip(keys, key if isinstance(key, tuple) else (key,)))
        row.update({
            "n_ok": len(ok), "not_ok": int((g.status != "ok").sum()),
            "p50_ms": pct(ok.ms, 50), "p95_ms": pct(ok.ms, 95), "p99_ms": pct(ok.ms, 99),
            "rep_p50_min": rep_p50.min() if len(rep_p50) else float("nan"),
            "rep_p50_max": rep_p50.max() if len(rep_p50) else float("nan"),
            "rep_p95_min": rep_p95.min() if len(rep_p95) else float("nan"),
            "rep_p95_max": rep_p95.max() if len(rep_p95) else float("nan"),
        })
        statuses = g.status.value_counts()
        row["statuses"] = ", ".join(f"{s}={n}" for s, n in statuses.items() if s != "ok")
        rows.append(row)
    return pd.DataFrame(rows)


def tables_reads(reads: pd.DataFrame, out: Path) -> None:
    checks = reads[reads.op == "check"].copy()
    summary = latency_summary(checks, ["scale", "shape", "strategy"])
    ok = checks[checks.status == "ok"]
    wrong = ok[ok.correct.astype(str) == "False"].groupby(["scale", "shape", "strategy"], observed=True).size()
    summary["wrong_answers"] = [int(wrong.get((r.scale, r.shape, r.strategy), 0)) for r in summary.itertuples()]
    write_table(out, "checks", "Check latency", [
        "All repetitions pooled; spread = min-max over repetitions of the per-repetition percentile.",
        "wrong_answers: completed checks whose answer differs from the oracle's.",
    ], summary)

    checks["outcome"] = np.where(checks.expected.astype(str) == "True", "allow", "deny")
    by_outcome = latency_summary(checks, ["scale", "shape", "strategy", "outcome"])
    write_table(out, "checks_by_outcome", "Check latency by expected outcome", [],
                by_outcome[["scale", "shape", "strategy", "outcome", "n_ok", "p50_ms", "p95_ms", "p99_ms", "statuses"]])

    allow = checks[(checks.outcome == "allow") & (checks.status == "ok")]
    depth = (allow.groupby(["scale", "shape", "depth", "strategy"], observed=True).ms.median()
             .unstack("strategy").reset_index())
    depth["depth"] = depth["depth"].astype(int)
    write_table(out, "checks_by_depth", "Median ALLOW check latency (ms) by path depth",
                ["Depth: oracle minimum number of tuple edges from the object to the user."], depth)

    others = latency_summary(reads[reads.op != "check"], ["op", "scale", "shape", "strategy"])
    sized = reads[(reads.op != "check") & (reads.status == "ok")].copy()
    sized["size"] = pd.to_numeric(sized.result, errors="coerce")      # result column also holds check booleans
    sizes = sized.groupby(["op", "scale", "shape", "strategy"], observed=True)["size"].mean()
    others["mean_result_size"] = [sizes.get((r.op, r.scale, r.shape, r.strategy), float("nan"))
                                  for r in others.itertuples()]
    write_table(out, "lookups_expands", "Lookup and expand latency", [
        "mean_result_size: mean number of objects (lookup) or users (expand) returned.",
    ], others)


def tables_writes(writes: pd.DataFrame, out: Path) -> None:
    do = writes[writes.phase == "do"].copy()
    summary = latency_summary(do, ["scale", "shape", "op_type", "strategy"])
    rows = do[do.status == "ok"].groupby(["scale", "shape", "op_type", "strategy"], observed=True)[
        ["tuples_inserted", "tuples_revoked", "derived_inserted", "derived_deleted"]].mean()
    for col in rows.columns:
        summary[f"mean_{col}"] = [rows[col].get((r.scale, r.shape, r.op_type, r.strategy), float("nan"))
                                  for r in summary.itertuples()]
    write_table(out, "writes", "Write latency and rows touched (the 'do' half of each pair)", [
        "derived rows: closure rows (B) or user_roles + role_permissions rows (C); A derives nothing.",
    ], summary)


def tables_storage(storage: pd.DataFrame, expressiveness: pd.DataFrame, out: Path) -> None:
    owner = {"public.relationship_tuples": "shared (tuples)", "rebac_closure.closure": "B: closure"}
    storage = storage.copy()
    storage["part"] = storage.table.map(lambda t: owner.get(t, "C: RBAC tables" if t.startswith("rbac.") else "shared (other)"))
    agg = (storage.groupby(["scale", "shape", "part"], observed=True)[["rows", "heap_bytes", "index_bytes", "total_bytes"]]
           .sum().reset_index())
    for col in ("heap_bytes", "index_bytes", "total_bytes"):
        agg[col.replace("_bytes", "_MB")] = agg.pop(col) / 2**20
    write_table(out, "storage", "Storage after load (pg_table_size = heap incl. TOAST/FSM/VM; pg_indexes_size)", [
        "Strategy A reads the shared tuple table only; B adds the closure; C adds the RBAC tables.",
        "Rows are pg_class.reltuples after VACUUM ANALYZE.",
    ], agg)
    if not expressiveness.empty:
        piv = expressiveness.pivot_table(index=["scale", "shape"], columns="metric", values="value",
                                         aggfunc="first", observed=True).reset_index()
        for col in piv.columns[2:]:
            piv[col] = pd.array(pd.to_numeric(piv[col]).round(), dtype="Int64")
        write_table(out, "expressiveness", "Expressiveness: what each derived representation needs", [
            "rbac_*: rbac.stats() right after rbac.rebuild() (canonical catalogue).",
        ], piv)


def statement_timeout_s(results: Path) -> float | None:
    env_path = results / "env.json"
    if not env_path.exists():
        return None
    value = json.loads(env_path.read_text(encoding="utf-8")).get("profile", {}).get("statement_timeout_s")
    return float(value) if value is not None else None


def mixed_ops_by_scale(results: Path) -> dict[str, int]:
    """The profile's mixed_ops per scale, from env.json (base value plus scale overrides)."""
    env_path = results / "env.json"
    if not env_path.exists():
        return {}
    profile = json.loads(env_path.read_text(encoding="utf-8")).get("profile", {})
    base = profile.get("mixed_ops")
    over = profile.get("scale_overrides", {})
    return {s: int(over.get(s, {}).get("mixed_ops", base)) for s in SCALE_ORDER if base is not None}


def phase_gap(reads: pd.DataFrame, mixed: pd.DataFrame) -> pd.DataFrame:
    """Median latency of the SAME checks in the reads phase and in the mixed phase (checks with no
    write pending), per configuration and strategy. Both phases index one workload list: the n-th
    read of a mixed sequence is check n (benchmark.phase_mixed), and a reads-phase row's seq is its
    check's index. Both medians are over ok checks only."""
    r = reads[(reads.op == "check") & (reads.status == "ok")]
    m = mixed[mixed.kind == "read"].sort_values(["scale", "shape", "strategy", "ratio", "seq"]).copy()
    m["check_index"] = m.groupby(["scale", "shape", "strategy", "ratio"], observed=True).cumcount()
    m = m[(m.status == "ok") & (m.phase.isna() | (m.phase.astype(str) == ""))]
    rows = []
    for (scale, shape, strategy), gm in m.groupby(["scale", "shape", "strategy"], observed=True):
        gr_all = r[(r.scale == scale) & (r["shape"] == shape) & (r.strategy == strategy)]
        n_checks = int(reads[(reads.op == "check") & (reads.scale == scale) & (reads["shape"] == shape)].seq.max()) + 1
        used = {int(i) % n_checks for i in gm.check_index}        # the sequence wraps around the list
        gr = gr_all[gr_all.seq.isin(used)]
        if not len(gr):
            continue
        rm, mm = float(gr.ms.median()), float(gm.ms.median())
        rows.append({"scale": scale, "shape": shape, "strategy": strategy, "checks": len(used),
                     "reads_median_ms": rm, "mixed_median_ms": mm, "reads_over_mixed": rm / mm})
    return pd.DataFrame(rows)


def tables_phase_gap(reads: pd.DataFrame, mixed: pd.DataFrame, out: Path, explained: bool = False) -> pd.DataFrame:
    """explained: the results directory holds the plan-cache investigation (investigation/), which
    explains the difference; the note then says so."""
    t = phase_gap(reads, mixed)
    cause = ("Cause (investigation*.md): PostgreSQL re-plans Strategy A's queries on every call right after VACUUM "
             "(all pages all-visible) and reuses a generic plan after writes; the reads phase ran right after "
             "VACUUM ANALYZE, the mixed phase after the write phase." if explained else
             "The cause of the difference was not determined.")
    write_table(out, "phase_gap", "Same checks, two phases: median check latency in the reads and mixed phases", [
        "checks: distinct checks the mixed phase ran (the first checks of the workload list); reads_median_ms is "
        "the reads-phase median over those same checks (all repetitions); mixed_median_ms over the mixed-phase "
        "executions with no write pending, all ratios. reads_over_mixed > 1: the check ran faster in the mixed phase.",
        "The two phases differ in order (reads run first, right after VACUUM ANALYZE; mixed runs after the write "
        "phase) and in connection use (reads interleave three connections in blocks of 250 operations; each mixed "
        "sequence uses one connection). " + cause,
    ], t)
    return t



def _ranking_changes(done: pd.DataFrame) -> bool | str:
    """Whether the order of the strategies that have a complete sequence at every ratio differs
    between ratios. A strategy missing at some ratio is left out rather than counted as a change."""
    ratios = sorted(set(done.ratio))
    if len(ratios) < 2:
        return "n/a"
    common = set.intersection(*(set(done[done.ratio == r].strategy) for r in ratios))
    if len(common) < 2:
        return "n/a"
    orders = {tuple(done[(done.ratio == r) & done.strategy.isin(common)].sort_values("total_s").strategy) for r in ratios}
    return len(orders) > 1


def tables_mixed(mixed: pd.DataFrame, out: Path, expected_ops: dict[str, int] | None = None) -> pd.DataFrame:
    """Total time per (scale, shape, ratio, strategy) sequence. A sequence is `complete` when it ran
    all of the profile's mixed_ops operations (a configuration stopped by its time cap leaves a partial
    one) and every operation returned ok (a depth_limit or timeout ends that operation early, so its
    time is not comparable). Only complete sequences are ranked and used for the crossover."""
    expected_ops = expected_ops or {}
    body = mixed[mixed.kind.isin(["read", "write"])]
    tot = (mixed.groupby(["scale", "shape", "ratio", "strategy"], observed=True)
           .agg(ops=("ms", "size"), total_s=("ms", lambda s: s.sum() / 1000),
                not_ok=("status", lambda s: int((s != "ok").sum())))
           .reset_index())
    body_ops = body.groupby(["scale", "shape", "ratio", "strategy"], observed=True).size()
    tot["ran_all_ops"] = [bool(body_ops.get((r.scale, r.shape, r.ratio, r.strategy), 0)
                               >= expected_ops.get(str(r.scale), 0)) for r in tot.itertuples()]
    tot["complete"] = tot.ran_all_ops & (tot.not_ok == 0)
    tot["ops_per_s"] = tot.ops / tot.total_s
    ranked = tot[tot.complete]
    rank = ranked.groupby(["scale", "shape", "ratio"], observed=True).total_s.rank(method="min").astype(int)
    tot["rank"] = pd.Series(rank, dtype="Int64").reindex(tot.index)
    tot["ratio"] = tot.ratio.map(lambda r: f"{r}:1")
    write_table(out, "mixed", "Mixed read:write workloads (total client-side time per sequence)", [
        "rank 1 = fastest strategy at that ratio, among complete sequences only. "
        "Write slots alternate the do and undo of a pair; ops includes a final undo (write_tail) "
        "when the sequence ended with a write pending.",
        "complete: the sequence ran all of the profile's operations (ran_all_ops) and none returned "
        "a status other than ok. Incomplete sequences are listed but not ranked.",
    ], tot)
    cross = []
    for (scale, shape), g in tot.groupby(["scale", "shape"], observed=True):
        done = g[g.complete]
        order = {ratio: " < ".join(str(s) for s in gg.sort_values("total_s").strategy) for ratio, gg in done.groupby("ratio")}
        excluded = sorted(f"{r.strategy} {r.ratio}" for r in g[~g.complete].itertuples())
        cross.append({"scale": scale, "shape": shape,
                      **{f"ranking {r}": o for r, o in sorted(order.items(), key=lambda kv: -int(kv[0].split(":")[0]))},
                      "ranking changes": _ranking_changes(done),
                      "excluded (incomplete)": ", ".join(excluded)})
    cols = ["scale", "shape"] + [f"ranking {r}:1" for r in (1000, 100, 10, 1)] + ["ranking changes", "excluded (incomplete)"]
    cross_df = pd.DataFrame(cross)
    write_table(out, "crossover", "Strategy ranking per read:write ratio (fastest first)", [
        "Complete sequences only (see mixed.md). A ranking lists only the strategies with a complete "
        "sequence at that ratio; strategies not built within their caps are absent.",
        "ranking changes: the order of the strategies complete at every ratio differs between ratios "
        "(n/a when fewer than two strategies are complete at every ratio).",
    ], cross_df[[c for c in cols if c in cross_df]])
    return tot


def tables_consistency(cons: pd.DataFrame, out: Path) -> None:
    rows = []
    for (scale, shape, strategy, iso), g in cons.groupby(["scale", "shape", "strategy", "isolation"], observed=True):
        rev = g[g.event == "revoke_committed"]
        checks = g[g.event == "check"]
        commit_ns = float(rev.end_ns.iloc[0]) if len(rev) else float("nan")
        after = checks[checks.start_ns > commit_ns]
        allow_after = after[after.result.astype(str) == "True"]
        deny_after = after[after.result.astype(str) == "False"]
        new_txn = g[g.event == "check_new_transaction"].result
        rows.append({"scale": scale, "shape": shape, "strategy": strategy, "isolation": iso,
                     "checks": len(checks), "started_after_commit": len(after),
                     "allow_after_commit": len(allow_after),
                     "first_deny_after_commit_ms": ((deny_after.start_ns.min() - commit_ns) / 1e6) if len(deny_after) else float("nan"),
                     "new_transaction_result": new_txn.iloc[0] if len(new_txn) else "",
                     "not_ok": int((g.status != "ok").sum())})
    write_table(out, "consistency", "Consistency: revocation committed while a reader checks in one transaction", [
        "allow_after_commit: checks that STARTED after the revoke committed and still returned ALLOW.",
        "READ COMMITTED takes a snapshot per statement; REPEATABLE READ keeps the transaction's first snapshot.",
    ], pd.DataFrame(rows))


def _build_progress(detail: object) -> dict[str, object]:
    """Measured progress of a cancelled build, from the JSON detail benchmark.phase_load records."""
    try:
        d = json.loads(str(detail))
    except (TypeError, ValueError):
        return {}
    if not isinstance(d, dict):
        return {}
    staged = {k: v for k, v in d.get("rows_inserted_by_table", {}).items() if k.startswith("pg_temp.")}
    return {"build_elapsed_s": d.get("elapsed_s"), "cap_s": d.get("cap_s"),
            "cap_kind": "reduced" if str(d.get("cap_kind", "")).startswith("reduced") else "standard",
            "rows_built": d.get("rows_built"), "rows_per_s": d.get("rows_per_s"),
            "rows_staged": sum(staged.values()) if staged else 0}


def tables_infeasible(infeasible: pd.DataFrame, out: Path) -> None:
    if infeasible.empty:
        write_table(out, "infeasible", "Infeasible runs (a cap was exceeded)", [],
                    pd.DataFrame({"note": ["no cap was exceeded"]}))
        return
    t = infeasible[["scale", "shape", "scope", "strategy", "phase", "reason", "elapsed_s", "max_db_bytes"]].copy()
    t = t.rename(columns={"elapsed_s": "config_elapsed_s"})
    progress = pd.DataFrame([_build_progress(d) if s == "strategy" else {}
                             for s, d in zip(infeasible.scope, infeasible.detail)], index=t.index)
    for col in ("build_elapsed_s", "cap_s", "cap_kind", "rows_built", "rows_per_s", "rows_staged"):
        t[col] = progress[col] if col in progress else ""
    for col in ("cap_s", "rows_built", "rows_staged"):
        t[col] = pd.array(pd.to_numeric(t[col], errors="coerce").round(), dtype="Int64")
    t["max_db_GB"] = t.pop("max_db_bytes") / 2**30
    write_table(out, "infeasible", "Infeasible runs (a cap was exceeded)", [
        "scope=strategy: that strategy could not be built within its cap; the others ran.",
        "scope=config: the configuration stopped at this phase; earlier phases' data is kept.",
        "config_elapsed_s: time since the configuration started when the cap was hit.",
        "build_elapsed_s, rows_built, rows_per_s: measured progress of the cancelled build (rolled back). "
        "rows_built counts rows inserted into the strategy's derived tables "
        "(pg_stat_all_tables.n_tup_ins, which includes rolled-back inserts); rows_staged counts rows in "
        "the build's temporary staging tables. These are measurements, not projections.",
        "cap_kind: reduced = the approved 30-minute attempt for builds that planning probes projected "
        "far above the standard cap (CLAUDE.md 11.3).",
    ], t)


def _compared(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Per key: checks run, checks completed and compared with the oracle label, and mismatches."""
    if df.empty or "correct" not in df:
        return pd.DataFrame(columns=keys + ["run", "compared", "mismatches", "not_compared"])
    d = df.assign(compared=df.correct.astype(str).isin(["True", "False"]),
                  mismatch=df.correct.astype(str) == "False")
    t = (d.groupby(keys, observed=True)
          .agg(run=("correct", "size"), compared=("compared", "sum"), mismatches=("mismatch", "sum"))
          .reset_index())
    # checks with no answer to compare, by status (depth_limit, timeout, skipped_after_timeouts, ...)
    missing = d[~d.compared].groupby(keys + ["status"], observed=True).size()
    t["not_compared"] = [", ".join(f"{s}={n}" for (*k, s), n in missing.items()
                                   if tuple(str(x) for x in k) == tuple(str(getattr(r, c)) for c in keys))
                         for r in t.itertuples()]
    return t


def tables_verification(reads: pd.DataFrame, mixed: pd.DataFrame, verify: pd.DataFrame,
                        infeasible: pd.DataFrame, out: Path) -> None:
    """Correctness evidence per configuration and strategy: oracle comparison of every completed
    check (reads and mixed phases) and the derived-state verification (diff() against a full
    recomputation), including where it was skipped or the strategy was infeasible."""
    keys = ["scale", "shape", "strategy"]
    r = _compared(reads[reads.op == "check"] if not reads.empty else reads, keys)
    m = _compared(mixed[mixed.kind == "read"] if not mixed.empty else mixed, keys)
    t = r.merge(m, on=keys, how="outer", suffixes=("_reads", "_mixed"))
    status: dict[tuple[str, str, str], str] = {}
    if not verify.empty:
        for v in verify[verify.check.str.endswith("_diff_empty")].itertuples():
            detail = "" if pd.isna(v.detail) else f" ({v.detail})"
            status[(str(v.scale), str(v.shape), v.check.removesuffix("_diff_empty"))] = f"{v.status}{detail}"
    if not infeasible.empty:
        for i in infeasible[infeasible.scope == "strategy"].itertuples():
            status.setdefault((str(i.scale), str(i.shape), str(i.strategy)), f"not built: {i.reason}")
    t["full_state_verification"] = [
        "n/a (no derived state)" if row.strategy == "rebac_cte"
        else status.get((str(row.scale), str(row.shape), str(row.strategy)), "not run (configuration stopped)")
        for row in t.itertuples()]
    for (sc, sh, st), text in status.items():          # strategies that never ran a check
        if not ((t["scale"].astype(str) == sc) & (t["shape"].astype(str) == sh) & (t["strategy"].astype(str) == st)).any():
            t.loc[len(t)] = {"scale": sc, "shape": sh, "strategy": st, "full_state_verification": text}
    for col in ("run_reads", "compared_reads", "mismatches_reads", "run_mixed", "compared_mixed", "mismatches_mixed"):
        t[col] = pd.array(t[col], dtype="Int64")
    t = t.fillna({"not_compared_reads": "", "not_compared_mixed": ""})
    t = t[keys + ["run_reads", "compared_reads", "mismatches_reads", "not_compared_reads",
                  "run_mixed", "compared_mixed", "mismatches_mixed", "not_compared_mixed", "full_state_verification"]]
    totals = []
    for phase, df in (("reads", reads[reads.op == "check"] if not reads.empty else reads),
                      ("mixed", mixed[mixed.kind == "read"] if not mixed.empty else mixed)):
        if df.empty:
            continue
        compared = df.correct.astype(str).isin(["True", "False"])
        missing = df[~compared].status.value_counts()
        totals.append({"phase": phase, "checks_run": len(df), "compared": int(compared.sum()),
                       "mismatches": int((df.correct.astype(str) == "False").sum()),
                       "not_compared": ", ".join(f"{k}={v}" for k, v in missing.items()),
                       "configurations": df.groupby(["scale", "shape"], observed=True).ngroups})
    write_table(out, "verification_totals", "Correctness evidence, totals over all configurations", [
        "checks_run: benchmarked checks (reads phase: all repetitions; mixed phase: all ratios, including "
        "checks run while a write was pending). compared / mismatches / not_compared as in verification.md.",
    ], pd.DataFrame(totals))
    write_table(out, "verification", "Correctness evidence", [
        "compared: completed checks whose answer was compared with the oracle's label "
        "(mixed phase: the label for the state the check ran on, including a pending write).",
        "mismatches: compared checks whose answer differed from the oracle's.",
        "not_compared: checks that returned no answer, by status (depth_limit = Strategy A's documented "
        "max-depth error; the result is indeterminate, not wrong).",
        "full_state_verification: diff() of the stored derived state against a full recomputation, "
        "after all phases; skipped where the build took longer than the profile's verify_max_build_s.",
    ], t)


def tables_status_totals(frames: dict[str, pd.DataFrame], out: Path) -> None:
    """Operations per phase and status over all configurations (nothing is dropped)."""
    rows = []
    for phase, df in frames.items():
        if df.empty:
            continue
        if phase == "reads":
            groups = [(f"reads: {op}", g) for op, g in df.groupby("op")]
        elif phase == "consistency":
            groups = [("consistency", df)]
        else:
            groups = [(phase, df)]
        for name, g in groups:
            row: dict[str, object] = {"phase": name, "operations": len(g)}
            for status, n in g.status.value_counts().items():
                row[str(status)] = int(n)
            rows.append(row)
    t = pd.DataFrame(rows)
    for col in t.columns[2:]:
        t[col] = pd.array(t[col], dtype="Int64")
    write_table(out, "status_totals", "Operations by phase and status, all configurations", [
        "Every recorded timed operation of every repetition (warm-up operations are not recorded). Empty = 0.",
    ], t)



def tables_load(load: pd.DataFrame, out: Path) -> None:
    steps = load[~load.step.str.startswith("power")][["scale", "shape", "step", "seconds", "rows", "status", "detail"]]
    write_table(out, "load", "Load and build steps", [], steps)


def table_environment(results: Path, out: Path) -> None:
    env = json.loads((results / "env.json").read_text(encoding="utf-8"))
    settings = env["postgresql"]["settings"]
    rows = [{"item": k, "value": v} for k, v in (
        ("cpu", env["machine"].get("cpu")), ("cores / logical", f'{env["machine"].get("cores")} / {env["machine"].get("logical_processors")}'),
        ("ram_gb", env["machine"].get("ram_gb")), ("os", f'{env["machine"].get("os")} {env["machine"].get("os_version")}'),
        ("postgresql", env["postgresql"]["version"].split(",")[0]),
        ("python", env.get("python")),
        ("driver", f'psycopg {env["driver"]["psycopg"]} ({env["driver"]["implementation"]}), libpq {env["driver"]["libpq_version"]}'),
        ("git", f'{env["git"]["commit"]}{" (dirty)" if env["git"]["dirty"] else ""}'),
        ("profile", env["profile"]["name"]), ("power at start", json.dumps(env.get("power_at_start"))),
        ("power at end", json.dumps(env.get("power_at_end"))),
    )]
    for name, s in sorted(settings.items()):
        value = s["value"] if isinstance(s, dict) else s
        source = f' ({s["source"]})' if isinstance(s, dict) else ""
        rows.append({"item": name, "value": f"{value}{source}"})
    write_table(out, "environment", "Environment (results/env.json)", [], pd.DataFrame(rows))



# --- report summaries (compact pivots of the tables above; still computed from raw only) ----

SHORT = {"rebac_cte": "A", "rebac_closure": "B", "rbac": "C"}


def _pivot_pct(df: pd.DataFrame, keys: list[str], qs: tuple[int, ...]) -> pd.DataFrame:
    """One row per key: <A|B|C>_p<q>_ms over ok operations, plus <A|B|C>_not_ok."""
    rows = []
    for key, g in df.groupby(keys, observed=True):
        row = dict(zip(keys, key if isinstance(key, tuple) else (key,)))
        for strategy in STRATEGY_ORDER:
            gs = g[g.strategy == strategy]
            ok = gs[gs.status == "ok"]
            for q in qs:
                row[f"{SHORT[strategy]}_p{q}_ms"] = pct(ok.ms, q) if len(gs) else float("nan")
            row[f"{SHORT[strategy]}_not_ok"] = int((gs.status != "ok").sum()) if len(gs) else pd.NA
        rows.append(row)
    out = pd.DataFrame(rows)
    for strategy in STRATEGY_ORDER:
        out[f"{SHORT[strategy]}_not_ok"] = pd.array(out[f"{SHORT[strategy]}_not_ok"], dtype="Int64")
    return out


def summary_checks(reads: pd.DataFrame, out: Path) -> None:
    checks = reads[reads.op == "check"]
    t = _pivot_pct(checks, ["scale", "shape"], (50, 99))
    t["A_over_B_p50"] = t.A_p50_ms / t.B_p50_ms
    t["A_over_C_p50"] = t.A_p50_ms / t.C_p50_ms
    t["C_over_B_p50"] = t.C_p50_ms / t.B_p50_ms
    allow = checks[checks.expected.astype(str) == "True"]
    max_depth = allow.groupby(["scale", "shape"], observed=True).depth.max()
    t["max_allow_depth"] = pd.array([max_depth.get((r.scale, r.shape)) for r in t.itertuples()], dtype="Int64")
    cols = ["scale", "shape", "A_p50_ms", "B_p50_ms", "C_p50_ms", "A_p99_ms", "B_p99_ms", "C_p99_ms",
            "A_over_B_p50", "A_over_C_p50", "C_over_B_p50", "A_not_ok", "max_allow_depth"]
    write_table(out, "summary_checks", "Summary: check latency per strategy (ms)", [
        "A = recursive CTE, B = closure, C = RBAC. Percentiles over completed (ok) checks of all repetitions.",
        "A_over_B_p50 = A_p50_ms / B_p50_ms (likewise A_over_C, C_over_B). Empty where a strategy was not built.",
        "A_not_ok: checks with no answer (depth_limit). max_allow_depth: deepest realized ALLOW path in the workload.",
    ], t[cols])


def summary_lookups(reads: pd.DataFrame, out: Path) -> None:
    other = reads[reads.op != "check"]
    t = _pivot_pct(other, ["op", "scale", "shape"], (50, 99))
    sized = other[other.status == "ok"].copy()
    sized["size"] = pd.to_numeric(sized.result, errors="coerce")
    size = sized.groupby(["op", "scale", "shape"], observed=True)["size"].mean()
    t["mean_result_size"] = [size.get((r.op, r.scale, r.shape), float("nan")) for r in t.itertuples()]
    t["A_over_B_p50"] = t.A_p50_ms / t.B_p50_ms
    t["A_over_C_p50"] = t.A_p50_ms / t.C_p50_ms
    cols = ["op", "scale", "shape", "A_p50_ms", "B_p50_ms", "C_p50_ms", "A_p99_ms", "B_p99_ms", "C_p99_ms",
            "A_over_B_p50", "A_over_C_p50", "A_not_ok", "mean_result_size"]
    write_table(out, "summary_lookups", "Summary: lookup and expand latency per strategy (ms)", [
        "Percentiles over completed operations. A_not_ok: depth_limit, timeout or skipped_after_timeouts.",
        "mean_result_size: mean number of objects (lookup) or users (expand) returned, over completed operations.",
    ], t[cols])


def summary_writes(writes: pd.DataFrame, out: Path, timeout_s: float | None = None) -> None:
    do = writes[writes.phase == "do"].copy()
    t = _pivot_pct(do, ["scale", "shape", "op_type"], (50,))
    ok = do[do.status == "ok"].copy()
    ok["derived"] = (pd.to_numeric(ok.derived_inserted, errors="coerce").fillna(0)
                     + pd.to_numeric(ok.derived_deleted, errors="coerce").fillna(0))
    derived = ok.groupby(["scale", "shape", "op_type", "strategy"], observed=True).derived.mean()
    for strategy in ("rebac_closure", "rbac"):
        t[f"{SHORT[strategy]}_mean_derived_rows"] = [
            derived.get((r.scale, r.shape, r.op_type, strategy), float("nan")) for r in t.itertuples()]
    t["B_over_A_p50"] = t.B_p50_ms / t.A_p50_ms
    t["C_over_A_p50"] = t.C_p50_ms / t.A_p50_ms
    cols = ["scale", "shape", "op_type", "A_p50_ms", "B_p50_ms", "C_p50_ms", "B_over_A_p50", "C_over_A_p50",
            "B_mean_derived_rows", "C_mean_derived_rows", "B_not_ok", "C_not_ok"]
    if timeout_s is not None:
        slow = ok[ok.ms > timeout_s * 1000].groupby(["scale", "shape", "op_type", "strategy"], observed=True).size()
        n_ok = ok.groupby(["scale", "shape", "op_type", "strategy"], observed=True).size()
        for strategy in STRATEGY_ORDER:
            t[f"{SHORT[strategy]}_over_limit"] = pd.array(
                [int(slow.get((r.scale, r.shape, r.op_type, strategy), 0)) if (r.scale, r.shape, r.op_type, strategy) in n_ok
                 else pd.NA for r in t.itertuples()], dtype="Int64")
            t[f"{SHORT[strategy]}_n_ok"] = pd.array(
                [int(n_ok.get((r.scale, r.shape, r.op_type, strategy), 0)) if (r.scale, r.shape, r.op_type, strategy) in n_ok
                 else pd.NA for r in t.itertuples()], dtype="Int64")
        cols += ["A_n_ok", "A_over_limit", "B_n_ok", "B_over_limit", "C_n_ok", "C_over_limit"]
    write_table(out, "summary_writes", "Summary: write latency per strategy (ms), the 'do' half of each pair", [
        "p50 over completed writes of all repetitions. *_mean_derived_rows: mean closure rows (B) or "
        "user_roles + role_permissions rows (C) inserted plus deleted per completed write. *_not_ok: timeouts.",
        "*_n_ok: completed writes; *_over_limit: completed writes whose client-side time exceeded the profile's "
        "statement_timeout (labelled over_limit; see over_limit.md). The timeout bounds statement execution in the "
        "server; work done at commit is not covered by it.",
    ], t[cols])


def summary_storage(storage: pd.DataFrame, expressiveness: pd.DataFrame, load: pd.DataFrame, out: Path) -> None:
    part = storage.copy()
    part["part"] = part.table.map(lambda t: "tuples" if t == "public.relationship_tuples"
                                  else "closure" if t == "rebac_closure.closure"
                                  else "rbac" if t.startswith("rbac.") else "other")
    agg = part.groupby(["scale", "shape", "part"], observed=True)["total_bytes"].sum()
    exp = expressiveness.pivot_table(index=["scale", "shape"], columns="metric", values="value",
                                     aggfunc="first", observed=True)
    builds = {(str(r.scale), str(r.shape), r.step): r for r in load[load.step.str.startswith("build_")].itertuples()}
    rows = []
    for (scale, shape) in exp.index:
        def mb(p: str) -> float:
            return float(agg.get((scale, shape, p), float("nan"))) / 2**20

        def metric(name: str) -> float:
            return float(exp[name].get((scale, shape), float("nan"))) if name in exp else float("nan")
        cb = builds.get((str(scale), str(shape), "build_rebac_closure"))
        rb = builds.get((str(scale), str(shape), "build_rbac"))
        closure_built = cb is not None and cb.status == "ok"
        rbac_built = rb is not None and rb.status == "ok"
        tuples = metric("active_tuples")
        rows.append({
            "scale": scale, "shape": shape, "active_tuples": tuples, "tuples_MB": mb("tuples"),
            "closure_rows": metric("closure_rows") if closure_built else float("nan"),
            "closure_MB": mb("closure") if closure_built else float("nan"),
            "closure_rows_per_tuple": metric("closure_rows") / tuples if closure_built else float("nan"),
            "closure_build_s": float(cb.seconds) if closure_built else float("nan"),
            "rbac_assignments": (metric("rbac_user_role_assignments") + metric("rbac_role_permission_assignments"))
                                if rbac_built else float("nan"),
            "rbac_MB": mb("rbac") if rbac_built else float("nan"),
            "rbac_build_s": float(rb.seconds) if rbac_built else float("nan"),
            "not_built": ", ".join(n for n, b, x in (("closure", closure_built, cb), ("rbac", rbac_built, rb))
                                   if x is not None and not b),
        })
    t = pd.DataFrame(rows)
    for col in ("active_tuples", "closure_rows", "rbac_assignments"):
        t[col] = pd.array(pd.to_numeric(t[col]).round(), dtype="Int64")
    write_table(out, "summary_storage", "Summary: derived-state size and build time per configuration", [
        "*_MB: pg_total_relation_size (heap + indexes) after load. tuples = public.relationship_tuples (shared by all).",
        "closure_rows: rows of rebac_closure.closure; rbac_assignments: user_roles + role_permissions rows.",
        "*_build_s: full build after the bulk load. not_built: the build exceeded its cap (see infeasible.md).",
    ], t)


def summary_mixed(tot: pd.DataFrame, out: Path, gap: pd.DataFrame | None = None) -> None:
    a_gap = ({(str(r.scale), str(r.shape)): float(r.reads_over_mixed)
              for r in gap[gap.strategy == "rebac_cte"].itertuples()} if gap is not None and not gap.empty else {})
    rows = []
    for (scale, shape, ratio), g in tot.groupby(["scale", "shape", "ratio"], observed=True, sort=False):
        row = {"scale": scale, "shape": shape, "ratio": ratio}
        for strategy in STRATEGY_ORDER:
            gs = g[g.strategy == strategy]
            row[f"{SHORT[strategy]}_total_s"] = (float(gs.total_s.iloc[0]) if len(gs) and bool(gs.complete.iloc[0])
                                                 else float("nan"))
        done = g[g.complete].sort_values("total_s")
        row["order"] = " < ".join(SHORT[str(s)] for s in done.strategy)
        row["margin"] = (float(done.total_s.iloc[1]) / float(done.total_s.iloc[0])) if len(done) >= 2 else float("nan")
        gap_a = a_gap.get((str(scale), str(shape)), float("nan"))
        row["A_reads_over_mixed"] = gap_a
        row["A_win_exceeds_A_gap"] = ("" if not len(done) or str(done.strategy.iloc[0]) != "rebac_cte" or len(done) < 2
                                      else bool(row["margin"] > gap_a))
        rows.append(row)
    t = pd.DataFrame(rows)
    t["_r"] = t.ratio.map(lambda r: -int(str(r).split(":")[0]))
    t["_s"] = t.scale.map(lambda v: SCALE_ORDER.index(str(v)))
    t["_h"] = t["shape"].map(lambda v: SHAPE_ORDER.index(str(v)))
    t = t.sort_values(["_s", "_h", "_r"]).drop(columns=["_r", "_s", "_h"])
    write_table(out, "summary_mixed", "Summary: mixed workload total time per strategy (s), complete sequences only", [
        "Empty where the sequence was incomplete or the strategy was not built (see mixed.md).",
        "order: fastest first. A = recursive CTE, B = closure, C = RBAC. margin: second-fastest total / fastest total.",
        "A_reads_over_mixed: Strategy A's phase gap for this configuration (phase_gap.md). Where A is fastest, "
        "A_win_exceeds_A_gap says whether A's margin is larger than that gap, i.e. whether A would still be fastest "
        "if its mixed-phase checks were as slow, relative to the mixed phase, as in the reads phase. "
        "This is a sensitivity check on the measured ranking, not a measurement.",
    ], t)


def summary_consistency(cons: pd.DataFrame, out: Path) -> None:
    rows = []
    for (strategy, iso), g in cons.groupby(["strategy", "isolation"], observed=True):
        configs = after_total = allow_after = 0
        first_deny: list[float] = []
        new_txn: list[str] = []
        for _, gc in g.groupby(["scale", "shape"], observed=True):
            rev = gc[gc.event == "revoke_committed"]
            if not len(rev):
                continue
            configs += 1
            commit_ns = float(rev.end_ns.iloc[0])
            checks = gc[(gc.event == "check") & (gc.start_ns > commit_ns)]
            after_total += len(checks)
            allow_after += int((checks.result.astype(str) == "True").sum())
            deny = checks[checks.result.astype(str) == "False"]
            if len(deny):
                first_deny.append((float(deny.start_ns.min()) - commit_ns) / 1e6)
            new_txn += list(gc[gc.event == "check_new_transaction"].result.astype(str))
        rows.append({"strategy": strategy, "isolation": iso, "configurations": configs,
                     "checks_started_after_commit": after_total, "allow_after_commit": allow_after,
                     "max_first_deny_after_commit_ms": max(first_deny) if first_deny else float("nan"),
                     "new_transaction_allow": sum(v == "True" for v in new_txn),
                     "not_ok": int((g.status != "ok").sum())})
    write_table(out, "summary_consistency", "Summary: consistency experiment per strategy and isolation level", [
        "Over all configurations where the experiment ran. allow_after_commit: checks that started after the "
        "revoke committed and still returned ALLOW. new_transaction_allow: checks in a new transaction after "
        "the reader's transaction that returned ALLOW (expected 0).",
    ], pd.DataFrame(rows))



# --- run context: profile, design constants, timeline and power, over-limit writes, crossover ----

REPO_ROOT = Path(__file__).resolve().parents[1]
PHASES = ["load", "reads", "writes", "mixed", "consistency", "plans", "verify"]


def table_profile(results: Path, out: Path) -> None:
    """The effective benchmark profile per scale (env.json: base values plus scale overrides)."""
    env_path = results / "env.json"
    if not env_path.exists():
        return
    prof = json.loads(env_path.read_text(encoding="utf-8")).get("profile", {})
    keys = ["checks", "reps", "warmup", "lookups", "expands", "writes_per_type", "mixed_ops", "statement_timeout_s",
            "timeout_skip_after", "config_time_cap_s", "build_time_cap_s", "build_timeout_s", "disk_cap_gb",
            "verify_max_build_s"]
    rows = []
    for scale in SCALE_ORDER:
        eff = {**prof, **prof.get("scale_overrides", {}).get(scale, {})}
        row: dict[str, object] = {"scale": scale}
        row.update({k: eff.get(k) for k in keys})
        row["ratios"] = ", ".join(f"{r}:1" for r in eff.get("ratios", []))
        row["reduced_build_caps"] = ", ".join(f"{k} {v} s" for k, v in sorted(eff.get("build_cap_overrides", {}).items()))
        rows.append(row)
    write_table(out, "profile", f"Benchmark profile per scale (results/env.json, profile {prof.get('name')!r})", [
        "Effective values: the profile's base values with each scale's overrides applied.",
    ], pd.DataFrame(rows))


def table_design(out: Path) -> None:
    """Design constants read from the SQL sources (the values the benchmarked code ran with)."""
    text = (REPO_ROOT / "sql" / "rebac_cte" / "010_traversal.sql").read_text(encoding="utf-8")
    m = re.search(r"current_setting\('rebac_cte\.max_depth', true\), ''\)::integer, (\d+)\)", text)
    rows = [{"constant": "rebac_cte.max_depth (default)", "value": int(m.group(1)) if m else pd.NA,
             "source": "sql/rebac_cte/010_traversal.sql"}]
    write_table(out, "design", "Design constants (read from the SQL sources)", [], pd.DataFrame(rows))


def _parse_logs(results: Path) -> pd.DataFrame:
    """Phase start times from the harness logs (<results>/logs/run_*.log). Lines are
    '[YYYY-MM-DD HH:MM:SS] LAUNCHER ...' or '[HH:MM:SS] <scale>_<shape>: <phase> ...' (the Phase 7
    launcher; the date is carried from the last launcher line and advanced when the clock wraps
    past midnight), or '[YYYY-MM-DD HH:MM:SS] <scale>_<shape>: <phase> ...' (the harness's own log).
    A configuration that was started more than once (abandoned after a power loss, then resumed)
    keeps only the events of its last attempt."""
    events = []
    for log in sorted((results / "logs").glob("run_*.log")):
        day = None
        last = None
        for line in log.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\[(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2})\] (S|M|L|XL)_(\w+?): (\w+)", line)
            if m:
                day = pd.Timestamp(m.group(1))
                last = pd.Timestamp(f"{m.group(1)} {m.group(2)}")
                events.append({"scale": m.group(3), "shape": m.group(4), "event": m.group(5), "time": last})
                continue
            m = re.match(r"\[(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2})\] (?:LAUNCHER|RUN)", line)
            if m:
                day = pd.Timestamp(m.group(1))
                last = pd.Timestamp(f"{m.group(1)} {m.group(2)}")
                continue
            m = re.match(r"\[(\d{2}:\d{2}:\d{2})\] (S|M|L|XL)_(\w+?): (\w+)", line)
            if not m or day is None:
                continue
            ts = pd.Timestamp(f"{day.date()} {m.group(1)}")
            if last is not None and ts < last:
                day += pd.Timedelta(days=1)
                ts += pd.Timedelta(days=1)
            last = ts
            events.append({"scale": m.group(2), "shape": m.group(3), "event": m.group(4), "time": ts})
    ev = pd.DataFrame(events)
    if ev.empty:
        return ev
    keep = []
    for _, g in ev.groupby(["scale", "shape"], sort=False):
        starts = g[g.event == "generate"].time
        keep.append(g[g.time >= starts.max()] if len(starts) else g)
    return pd.concat(keep).reset_index(drop=True)


def _battery_intervals(results: Path) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """On-battery intervals from results/power_events.csv (Windows Kernel-Power event 105, local time).
    Before the first event the state is the opposite of the first event's; after the last event the
    last state holds."""
    path = results / "power_events.csv"
    if not path.exists():
        return []
    ev = pd.read_csv(path)
    ev["t"] = pd.to_datetime(ev.local_time)
    ev["ac"] = ev.ac_online.astype(str).str.lower() == "true"
    out = []
    start = pd.Timestamp.min if bool(ev.ac.iloc[0]) else None
    for r in ev.itertuples():
        if not r.ac and start is None:
            start = r.t
        elif r.ac and start is not None:
            out.append((start, r.t))
            start = None
    if start is not None:
        out.append((start, pd.Timestamp.max))
    return out


def _overlap_s(a: pd.Timestamp, b: pd.Timestamp, intervals: list[tuple[pd.Timestamp, pd.Timestamp]]) -> float:
    return sum(max(0.0, (min(b, e) - max(a, s)).total_seconds()) for s, e in intervals)


def power_by_phase(results: Path) -> pd.DataFrame:
    """Per configuration and phase: start, end, minutes and minutes on battery."""
    ev = _parse_logs(results)
    if ev.empty:
        return pd.DataFrame()
    battery = _battery_intervals(results)
    rows = []
    for (scale, shape), g in ev.groupby(["scale", "shape"], sort=False):
        g = g.sort_values("time").reset_index(drop=True)
        end_t = g[g.event.isin(["completed", "infeasible"])].time.max()
        marks = {"load": g[g.event == "load"].time.min()}
        for ph in PHASES[1:]:
            t = g[g.event == ph].time
            if len(t):
                marks[ph] = t.min()
        starts = sorted((t, ph) for ph, t in marks.items() if pd.notna(t))
        for i, (t0, ph) in enumerate(starts):
            t1 = starts[i + 1][0] if i + 1 < len(starts) else end_t
            if pd.isna(t1):
                continue
            secs = (t1 - t0).total_seconds()
            bat = _overlap_s(t0, t1, battery)
            rows.append({"scale": scale, "shape": shape, "phase": ph, "start": t0.strftime("%Y-%m-%d %H:%M:%S"),
                         "end": t1.strftime("%Y-%m-%d %H:%M:%S"), "minutes": secs / 60, "battery_minutes": bat / 60,
                         "on_battery": "none" if bat == 0 else ("all" if bat >= secs else "part")})
    return pd.DataFrame(rows)


def tables_power(results: Path, out: Path) -> pd.DataFrame:
    t = power_by_phase(results)
    if t.empty:
        return t
    write_table(out, "power_by_phase", "Run timeline and power source per configuration phase", [
        "start/end: local time, from the harness logs (results/logs/run_<scale>.log). load includes the derived-state "
        "builds; reads includes lookups and expands.",
        "battery_minutes: overlap with the on-battery intervals in results/power_events.csv (Windows Kernel-Power "
        "event 105). on_battery: none / part / all of the phase.",
    ], t)
    cfg = (t.groupby(["scale", "shape"], sort=False)
            .agg(start=("start", "min"), end=("end", "max"), minutes=("minutes", "sum"),
                 battery_minutes=("battery_minutes", "sum"),
                 phases_on_battery=("phase", lambda s: ", ".join(p for p, b in zip(s, t.loc[s.index, "on_battery"])
                                                                 if b != "none")))
            .reset_index())
    write_table(out, "power_by_config", "Run timeline and power source per configuration", [
        "minutes: from the load phase's start to the configuration's end. phases_on_battery: phases with any "
        "minutes on battery (power_by_phase.md).",
    ], cfg)
    return t


def battery_phases(results: Path) -> set[tuple[str, str, str]]:
    """(scale, shape, phase) triples with any time on battery."""
    t = power_by_phase(results)
    return set() if t.empty else {(r.scale, r.shape, r.phase) for r in t.itertuples() if r.on_battery != "none"}


def tables_over_limit(writes: pd.DataFrame, mixed: pd.DataFrame, timeout_s: float | None, out: Path) -> pd.DataFrame:
    """Writes that completed (status ok) but whose client-side time exceeded the statement timeout:
    labelled over_limit. statement_timeout bounds statement execution in the server; work done at
    commit is not covered by it."""
    if timeout_s is None:
        return pd.DataFrame()
    limit_ms = timeout_s * 1000
    frames = []
    def done(df: pd.DataFrame) -> pd.Series:      # completed, or completed and reclassified as a timeout
        return (df.status == "ok") | (df["reclassified"] if "reclassified" in df else False)

    if not writes.empty:
        w = writes[done(writes) & (writes.ms > limit_ms)].copy()
        w["source_phase"] = "writes"
        frames.append(w[["scale", "shape", "strategy", "op_type", "source_phase", "phase", "rep", "seq", "ms"]
                        + (["reclassified"] if "reclassified" in w else [])])
    if not mixed.empty:
        m = mixed[mixed.kind.isin(["write", "write_tail"]) & done(mixed) & (mixed.ms > limit_ms)].copy()
        m["source_phase"] = "mixed"
        m["rep"] = m.ratio.map(lambda r: f"ratio {r}:1")
        frames.append(m[["scale", "shape", "strategy", "op_type", "source_phase", "phase", "rep", "seq", "ms"]
                        + (["reclassified"] if "reclassified" in m else [])])
    t = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    # undo retries (benchmark._undo): the first retry on a connection, per connection
    retries = []
    for source, df, conn_key in (("writes", writes, "rep"), ("mixed", mixed, "ratio")):
        if df.empty:
            continue
        r = df[df.phase.astype(str).str.startswith("undo_retry")]
        for row in r.itertuples():
            retries.append({"scale": row.scale, "shape": row.shape, "strategy": row.strategy, "source_phase": source,
                            "connection": f"rep {getattr(row, conn_key)}" if source == "writes" else f"ratio {row.ratio}:1",
                            "op_type": row.op_type, "seq": row.seq, "label": row.phase, "seconds": row.ms / 1000})
    rt = pd.DataFrame(retries)
    write_table(out, "undo_retries", "Undo retries: an undo that failed and was retried once without a timeout", [
        "benchmark._undo sets statement_timeout = 0 for the retry and then runs RESET statement_timeout, which "
        "restores the server default (no timeout), not the harness's per-session 30 s setting. Every later "
        "operation on that connection (the rest of that repetition's writes, or the rest of that mixed sequence) "
        "therefore ran with no statement timeout. Fixed in the harness after the Phase 7 run.",
        "connection: the repetition (writes phase) or ratio (mixed phase) whose connection the retry ran on. "
        "seconds: the retry only; the failed first attempt is not recorded.",
    ], rt if not rt.empty else pd.DataFrame({"note": ["none"]}))
    if t.empty:
        write_table(out, "over_limit", "Writes over the statement timeout", [], pd.DataFrame({"note": ["none"]}))
        return t
    first_retry: dict[tuple[str, str, str, str, str], float] = {}
    for row in retries:
        k = (str(row["scale"]), str(row["shape"]), str(row["strategy"]), row["source_phase"], row["connection"])
        first_retry[k] = min(first_retry.get(k, float("inf")), float(row["seq"]))
    t["after_undo_retry"] = [
        float(r.seq) >= first_retry.get((str(r.scale), str(r.shape), str(r.strategy), r.source_phase,
                                         f"rep {r.rep}" if r.source_phase == "writes" else str(r.rep)), float("inf"))
        for r in t.itertuples()]
    t["status"] = ["timeout (reclassified)" if r else "over_limit"
                   for r in (t["reclassified"] if "reclassified" in t else [False] * len(t))]
    t = t.drop(columns=[c for c in ("reclassified",) if c in t])
    t["seconds"] = t.pop("ms") / 1000
    write_table(out, "over_limit", f"Writes labelled over_limit: completed, but client-side time over {timeout_s:g} s", [
        "The raw status of these writes is ok. statement_timeout bounds a statement's execution in the server "
        "(work done at commit is not covered by it). after_undo_retry: the write ran on a connection after an "
        "undo retry had removed its statement timeout (undo_retries.md), so no limit was in force.",
        "phase: do / undo half of a write pair. rep: repetition (writes phase) or ratio (mixed phase).",
    ], t)
    counts = (t.groupby(["scale", "shape", "strategy", "op_type", "source_phase"], observed=True)
               .agg(over_limit=("seconds", "size"), after_undo_retry=("after_undo_retry", "sum"),
                    max_seconds=("seconds", "max")).reset_index())
    done_w = writes[done(writes)].groupby(["scale", "shape", "strategy", "op_type"], observed=True).size()
    done_m = (mixed[mixed.kind.isin(["write", "write_tail"]) & done(mixed)]
              .groupby(["scale", "shape", "strategy", "op_type"], observed=True).size())
    counts["completed"] = [int((done_w if r.source_phase == "writes" else done_m).get((r.scale, r.shape, r.strategy, r.op_type), 0))
                           for r in counts.itertuples()]
    counts["after_undo_retry"] = pd.array(counts.after_undo_retry.astype(int), dtype="Int64")
    counts = counts[["scale", "shape", "strategy", "op_type", "source_phase", "completed", "over_limit",
                     "after_undo_retry", "max_seconds"]]
    write_table(out, "over_limit_summary", f"over_limit writes per configuration, strategy and operation (limit {timeout_s:g} s)", [
        "completed: writes of this kind that completed (status ok) in that phase; over_limit: those whose "
        "client-side time exceeded the statement timeout; after_undo_retry: of those, the ones that ran after an "
        "undo retry had removed the connection's timeout; max_seconds: the longest.",
    ], counts)
    totals = counts.groupby("strategy", observed=True)[["completed", "over_limit", "after_undo_retry"]].sum().reset_index()
    totals = pd.concat([totals, pd.DataFrame([{"strategy": "all", **{c: totals[c].sum() for c in
                                                                    ("completed", "over_limit", "after_undo_retry")}}])],
                       ignore_index=True)
    for col in ("completed", "over_limit", "after_undo_retry"):
        totals[col] = pd.array(totals[col].astype(int), dtype="Int64")
    write_table(out, "over_limit_totals", "over_limit writes per strategy, all configurations", [
        "completed: only the configuration/operation kinds that had at least one over_limit write.",
    ], totals)
    return t


def tables_crossover_bracket(gap: pd.DataFrame | None, tot: pd.DataFrame, out: Path) -> None:
    """Where the fastest strategy changes to A as writes become more frequent, per configuration.
    measured: from the measured totals of complete sequences. conservative: counting a ratio as an A win
    only where A's margin exceeds A's own phase gap (phase_gap.md)."""
    a_gap = ({(str(r.scale), str(r.shape)): float(r.reads_over_mixed)
              for r in gap[gap.strategy == "rebac_cte"].itertuples()} if gap is not None and not gap.empty else {})
    rows = []
    for (scale, shape), g in tot.groupby(["scale", "shape"], observed=True):
        ratios = sorted({int(str(r).split(":")[0]) for r in g.ratio}, reverse=True)
        status: dict[int, str] = {}
        for r in ratios:
            done = g[(g.ratio == f"{r}:1") & g.complete].sort_values("total_s")
            if len(done) < 2 or "rebac_cte" not in set(done.strategy.astype(str)):
                status[r] = "n/a"
                continue
            if str(done.strategy.iloc[0]) != "rebac_cte":
                status[r] = "other"
                continue
            margin = float(done.total_s.iloc[1]) / float(done.total_s.iloc[0])
            status[r] = "A robust" if margin > a_gap.get((str(scale), str(shape)), float("inf")) else "A within gap"

        def bracket(wins: set[str]) -> str:
            known = [r for r in ratios if status[r] != "n/a"]
            if not known:
                return "n/a (fewer than two complete strategies)"
            a = [r for r in known if status[r] in wins]
            if not a:
                return "A fastest at no ratio"
            top = max(a)
            higher = [r for r in known if r > top]
            if not higher:
                return f"A fastest from {top}:1 (highest ratio measured)"
            return f"between {min(higher)}:1 and {top}:1"
        rows.append({"scale": scale, "shape": shape,
                     **{f"{r}:1": status[r] for r in ratios},
                     "measured": bracket({"A robust", "A within gap"}),
                     "conservative": bracket({"A robust"}),
                     "A_reads_over_mixed": a_gap.get((str(scale), str(shape)), float("nan"))})
    t = pd.DataFrame(rows)
    summary = []
    for col in ("measured", "conservative"):
        for value, g in t.groupby(col, sort=False):
            summary.append({"bracket_kind": col, "bracket": value, "configurations": len(g),
                            "which": ", ".join(f"{r.scale}_{r.shape}" for r in g.itertuples())})
    write_table(out, "crossover_bracket_summary", "Crossover brackets: how many configurations fall in each", [
        "From crossover_bracket.md.",
    ], pd.DataFrame(summary))
    write_table(out, "crossover_bracket", "Where A becomes the fastest strategy as the read:write ratio falls", [
        "Per ratio: other = B or C fastest; A robust = A fastest by a margin larger than A's phase gap; "
        "A within gap = A fastest by a smaller margin; n/a = fewer than two strategies (one of them A) complete.",
        "measured: the ratios between which the fastest strategy changes to A, from the measured totals. "
        "conservative: the same, counting only 'A robust' ratios as A wins. Complete sequences only (mixed.md).",
    ], t)


# --- combined results: manifest, provenance, timeout reclassification, investigation ---------

def read_manifest(results: Path) -> dict:
    """<results>/manifest.json (written when a results directory combines several runs), or {}."""
    path = results / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def reclassify_over_limit(df: pd.DataFrame, timeout_s: float | None, write_kinds: tuple[str, ...] | None) -> pd.DataFrame:
    """Writes that completed (status ok) but took longer than the statement timeout end to end are
    recorded as timeouts (reclassified = True), as the fixed harness records them. Applied only when
    the manifest asks for it, to every configuration alike. Rows other than writes are unchanged.
    The fixed harness's skip-after-N-timeouts rule is not emulated: later writes stay as recorded."""
    if df.empty or timeout_s is None:
        return df
    df = df.copy()
    is_write = df.kind.isin(list(write_kinds)) if write_kinds is not None else pd.Series(True, index=df.index)
    hit = is_write & (df.status == "ok") & (df.ms > timeout_s * 1000)
    df["reclassified"] = hit
    df.loc[hit, "status"] = "timeout"
    return df


def table_provenance(manifest: dict, out: Path) -> None:
    rows = [{"configuration": tag, **{k: v for k, v in info.items() if not isinstance(v, (dict, list))}}
            for tag, info in sorted(manifest.get("configurations", {}).items(),
                                    key=lambda kv: (SCALE_ORDER.index(kv[0].split("_")[0]),
                                                    SHAPE_ORDER.index(kv[0].split("_", 1)[1])))]
    notes = [f"{k}: {v}" for k, v in manifest.get("notes", {}).items()]
    write_table(out, "provenance", "Where each configuration's results come from (manifest.json)", notes,
                pd.DataFrame(rows))


INVESTIGATION_STEPS = ["P1_rotated", "P2_rotated", "P3_A_alone", "P4_rotated", "P5_rotated", "P6_A_alone",
                       "mixed_A", "P7_rotated", "P8_A_alone"]


def _a_median(step_dir: Path) -> float:
    r = _read(step_dir, "reads")
    if r is None:
        return float("nan")
    r = r[(r.op == "check") & (r.status == "ok") & (r.strategy == "rebac_cte")]
    return float((r.latency_ns / 1e6).median()) if len(r) else float("nan")


STATE_STEPS = ["S1_fresh", "S2_after_writes", "S3_after_vacuum", "S4_after_writes2", "S5_after_analyze"]
STATE_BEFORE = {"S1_fresh": "load (VACUUM ANALYZE)", "S2_after_writes": "A's write pairs",
                "S3_after_vacuum": "VACUUM only", "S4_after_writes2": "A's write pairs",
                "S5_after_analyze": "ANALYZE only"}


def tables_investigation_state(root: Path, out: Path) -> None:
    """--mode state: A's median per step, with the tuple table's pages and all-visible pages."""
    rows = []
    for cfg_dir in sorted(p for p in root.iterdir() if p.is_dir() and p.name.endswith("_state")):
        scale, shape = cfg_dir.name.removesuffix("_state").split("_", 1)
        stats = pd.read_csv(cfg_dir / "stats.csv")
        stats = stats[stats.table == "public.relationship_tuples"]
        for step in STATE_STEPS:
            st = stats[stats.step == step]
            rows.append({"scale": scale, "shape": shape, "step": step, "preceded_by": STATE_BEFORE[step],
                         "A_median_ms": _a_median(cfg_dir / step),
                         "relpages": int(st.relpages.iloc[0]) if len(st) else pd.NA,
                         "relallvisible": int(st.relallvisible.iloc[0]) if len(st) else pd.NA,
                         "n_dead_tup": int(st.n_dead_tup.iloc[0]) if len(st) else pd.NA,
                         "n_mod_since_analyze": int(st.n_mod_since_analyze.iloc[0]) if len(st) else pd.NA})
    if not rows:
        return
    t = pd.DataFrame(rows)
    for col in ("relpages", "relallvisible", "n_dead_tup", "n_mod_since_analyze"):
        t[col] = pd.array(t[col], dtype="Int64")
    write_table(out, "investigation_state", "Strategy A: VACUUM versus ANALYZE (A alone, median check latency, ms)", [
        "scripts/investigate_phase_gap.py --mode state. Each step is an A-alone reads pass (every check once) "
        "after the action in preceded_by. relpages, relallvisible, n_dead_tup, n_mod_since_analyze: "
        "public.relationship_tuples in pg_class / pg_stat_user_tables at that step (pg_class is updated only by "
        "VACUUM and ANALYZE, so it does not show pages that later writes made not-all-visible).",
    ], t)


PLANCACHE_VARIANTS = {"auto": "auto (as benchmarked)", "generic": "plan_cache_mode = force_generic_plan",
                      "custom": "plan_cache_mode = force_custom_plan", "jit_off": "jit = off"}


def tables_investigation_plancache(root: Path, out: Path) -> None:
    """--mode plancache: A's median per session setting, in the two database states."""
    rows = []
    for cfg_dir in sorted(p for p in root.iterdir() if p.is_dir() and p.name.endswith("_plancache")):
        scale, shape = cfg_dir.name.removesuffix("_plancache").split("_", 1)
        for state, label in (("allvisible", "after VACUUM ANALYZE (all-visible)"), ("afterwrites", "after writes")):
            row: dict[str, object] = {"scale": scale, "shape": shape, "state": label}
            for variant in PLANCACHE_VARIANTS:
                row[f"{variant}_ms"] = _a_median(cfg_dir / f"{state}_{variant}")
            row["custom_over_generic"] = row["custom_ms"] / row["generic_ms"]      # type: ignore[operator]
            rows.append(row)
    if not rows:
        return
    write_table(out, "investigation_plancache", "Strategy A: plan reuse versus re-planning (A alone, median, ms)", [
        "scripts/investigate_phase_gap.py --mode plancache. Session settings, set only for the investigation's "
        "own connections: " + "; ".join(f"{k} = {v}" for k, v in PLANCACHE_VARIANTS.items()) + ". "
        "generic = one plan reused for every call; custom = re-planned on every call.",
    ], pd.DataFrame(rows))


def tables_investigation(results: Path, out: Path) -> None:
    """Strategy A phase-gap investigation (scripts/investigate_phase_gap.py): median check latency
    per step on the same checks. A_mixed_checks_ms restricts every step to the checks the mixed
    sequence ran (its first checks, no write pending), so it compares directly with mixed_A."""
    root = results / "investigation"
    if not root.exists():
        return
    tables_investigation_state(root, out)
    tables_investigation_plancache(root, out)
    rows = []
    for cfg_dir in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.endswith(("_state", "_plancache"))):
        scale, shape = cfg_dir.name.split("_", 1)
        steps = pd.read_csv(cfg_dir / "steps.csv") if (cfg_dir / "steps.csv").exists() else pd.DataFrame()
        mixed = _read(cfg_dir / "mixed_A", "mixed")
        mixed_idx: set[int] = set()
        mixed_ms = float("nan")
        if mixed is not None:
            m = mixed[mixed.kind == "read"].sort_values("seq").copy()
            m["ms"] = m.latency_ns / 1e6
            m["check_index"] = range(len(m))
            m = m[(m.status == "ok") & (m.phase.isna() | (m.phase.astype(str) == ""))]
            mixed_idx, mixed_ms = set(m.check_index), float(m.ms.median())
        base_a = None
        for step in INVESTIGATION_STEPS:
            info = steps[steps.step == step] if not steps.empty else pd.DataFrame()
            row: dict[str, object] = {"scale": scale, "shape": shape, "step": step,
                                      "started": info.started_local.iloc[0] if len(info) else "",
                                      "seconds": float(info.seconds.iloc[0]) if len(info) else float("nan"),
                                      "on_ac": bool(info.on_ac_before.iloc[0]) and bool(info.on_ac_after.iloc[0])
                                      if len(info) else ""}
            if step == "mixed_A":
                row.update(A_median_ms=float("nan"), B_median_ms=float("nan"), C_median_ms=float("nan"),
                           A_mixed_checks_ms=mixed_ms)
            else:
                r = _read(cfg_dir / step, "reads")
                if r is None:
                    continue
                r = r[(r.op == "check") & (r.status == "ok")].copy()
                r["ms"] = r.latency_ns / 1e6
                for strategy in STRATEGY_ORDER:
                    rs = r[r.strategy == strategy]
                    row[f"{SHORT[strategy]}_median_ms"] = float(rs.ms.median()) if len(rs) else float("nan")
                ra = r[(r.strategy == "rebac_cte") & r.seq.isin(mixed_idx)]
                row["A_mixed_checks_ms"] = float(ra.ms.median()) if len(ra) else float("nan")
            if base_a is None and step == "P1_rotated":
                base_a = row["A_mixed_checks_ms"]
            row["A_over_P1"] = (row["A_mixed_checks_ms"] / base_a) if base_a else float("nan")   # type: ignore[operator]
            rows.append(row)
    if not rows:
        return
    t = pd.DataFrame(rows)[["scale", "shape", "step", "started", "seconds", "on_ac", "A_median_ms", "B_median_ms",
                            "C_median_ms", "A_mixed_checks_ms", "A_over_P1"]]
    write_table(out, "investigation", "Strategy A phase-gap investigation: median check latency per step (ms)", [
        "Steps in order (scripts/investigate_phase_gap.py): P1-P4 reads passes right after load and VACUUM ANALYZE "
        "(rotated = A, B, C in rotated blocks as in the harness; A_alone = A only); writes = the harness's write "
        "phase; P5, P6 after the writes; mixed_A = A's mixed sequence at 1000:1; then VACUUM ANALYZE; P7, P8.",
        "A/B/C_median_ms: over every check of the pass. A_mixed_checks_ms: A's median over the checks the mixed "
        "sequence ran (with no write pending), for a like-for-like comparison with mixed_A. "
        "A_over_P1: A_mixed_checks_ms / P1's.",
    ], t)


# --- figures -------------------------------------------------------------------------

def _grid(n: int) -> tuple[plt.Figure, np.ndarray]:
    cols = min(n, 2)
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(6 * cols, 4 * rows), squeeze=False)
    return fig, axes.ravel()


def figure_check_depth(reads: pd.DataFrame, figs: Path) -> None:
    allow = reads[(reads.op == "check") & (reads.status == "ok") & (reads.expected.astype(str) == "True")]
    for scale, gs in allow.groupby("scale", observed=True):
        shapes = [s for s in SHAPE_ORDER if s in set(gs["shape"])]
        fig, axes = _grid(len(shapes))
        for ax, shape in zip(axes, shapes):
            g = gs[gs["shape"] == shape]
            for strategy, gg in g.groupby("strategy", observed=True):
                med = gg.groupby("depth").ms.median()
                ax.plot(med.index, med.values, marker="o", label=STRATEGY_LABEL[strategy])
            ax.set_yscale("log"); ax.set_title(f"{scale} {shape}"); ax.set_xlabel("path depth (tuple edges)")
            ax.set_ylabel("median ALLOW check latency (ms)"); ax.grid(True, which="both", alpha=0.3)
        axes[0].legend()
        for ax in axes[len(shapes):]:
            ax.axis("off")
        fig.tight_layout(); fig.savefig(figs / f"check_latency_by_depth_{scale}.png", dpi=120); plt.close(fig)


def figure_writes(writes: pd.DataFrame, figs: Path) -> None:
    do = writes[(writes.phase == "do") & (writes.status == "ok")]
    for scale, gs in do.groupby("scale", observed=True):
        shapes = [s for s in SHAPE_ORDER if s in set(gs["shape"])]
        fig, axes = _grid(len(shapes))
        for ax, shape in zip(axes, shapes):
            med = gs[gs["shape"] == shape].groupby(["op_type", "strategy"], observed=True).ms.median().unstack("strategy")
            med.rename(columns=STRATEGY_LABEL).plot.bar(ax=ax, logy=True)
            ax.set_title(f"{scale} {shape}"); ax.set_ylabel("median latency (ms)"); ax.set_xlabel("")
            ax.tick_params(axis="x", rotation=40)
        for ax in axes[len(shapes):]:
            ax.axis("off")
        fig.tight_layout(); fig.savefig(figs / f"write_latency_{scale}.png", dpi=120); plt.close(fig)


def figure_mixed(tot: pd.DataFrame, figs: Path) -> None:
    for scale, gs in tot.groupby("scale", observed=True):
        shapes = [s for s in SHAPE_ORDER if s in set(gs["shape"])]
        fig, axes = _grid(len(shapes))
        for ax, shape in zip(axes, shapes):
            g = gs[(gs["shape"] == shape) & gs.complete].copy()     # complete sequences only (see mixed.md)
            g["reads_per_write"] = g.ratio.map(lambda r: int(r.split(":")[0]))
            for strategy, gg in g.groupby("strategy", observed=True):
                gg = gg.sort_values("reads_per_write")
                ax.plot(gg.reads_per_write, gg.total_s, marker="o", label=STRATEGY_LABEL[strategy])
            ax.set_xscale("log"); ax.set_yscale("log"); ax.set_title(f"{scale} {shape}")
            ax.set_xlabel("reads per write"); ax.set_ylabel("total time for the sequence (s)")
            ax.grid(True, which="both", alpha=0.3)
        axes[0].legend()
        for ax in axes[len(shapes):]:
            ax.axis("off")
        fig.tight_layout(); fig.savefig(figs / f"mixed_crossover_{scale}.png", dpi=120); plt.close(fig)


def figure_storage(storage: pd.DataFrame, figs: Path) -> None:
    part = storage.copy()
    part["part"] = part.table.map(lambda t: "B: closure" if t == "rebac_closure.closure"
                                  else "C: RBAC tables" if t.startswith("rbac.")
                                  else "shared tuples" if t == "public.relationship_tuples" else None)
    part = part.dropna(subset=["part"])
    agg = part.groupby(["scale", "shape", "part"], observed=True)[["heap_bytes", "index_bytes"]].sum() / 2**20
    for scale, gs in agg.groupby(level="scale", observed=True):
        g = gs.droplevel("scale")
        fig, ax = plt.subplots(figsize=(10, 4))
        labels = [f"{shape}\n{p}" for shape, p in g.index]
        ax.bar(labels, g.heap_bytes, label="heap"); ax.bar(labels, g.index_bytes, bottom=g.heap_bytes, label="indexes")
        ax.set_ylabel("MB"); ax.set_title(f"Storage after load, scale {scale}"); ax.legend()
        ax.tick_params(axis="x", rotation=60, labelsize=7)
        fig.tight_layout(); fig.savefig(figs / f"storage_{scale}.png", dpi=120); plt.close(fig)


# --- entry point -------------------------------------------------------------------------

def analyze(results: Path) -> list[Path]:
    tables, figs = results / "tables", results / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figs.mkdir(parents=True, exist_ok=True)
    reads, writes = load_all(results, "reads"), load_all(results, "writes")
    mixed, cons = load_all(results, "mixed"), load_all(results, "consistency")
    manifest = read_manifest(results)
    if manifest.get("reclassify_over_limit_writes"):
        timeout = statement_timeout_s(results)
        if not writes.empty:
            writes = reclassify_over_limit(writes.assign(kind="write"), timeout, None).drop(columns="kind")
        mixed = reclassify_over_limit(mixed, timeout, ("write", "write_tail"))
    if manifest:
        table_provenance(manifest, tables)
    tables_investigation(results, tables)
    storage, expressiveness = load_all(results, "storage"), load_all(results, "expressiveness")
    load = load_all(results, "load")
    table_environment(results, tables)
    table_profile(results, tables)
    table_design(tables)
    tables_power(results, tables)
    infeasible = load_all(results, "infeasible")
    tables_infeasible(infeasible, tables)
    tables_verification(reads, mixed, load_all(results, "verify"), infeasible, tables)
    tables_status_totals({"reads": reads, "mixed": mixed, "writes": writes, "consistency": cons}, tables)
    if not load.empty:
        tables_load(load, tables)
    if not reads.empty:
        tables_reads(reads, tables)
        figure_check_depth(reads, figs)
    if not writes.empty:
        tables_writes(writes, tables)
        figure_writes(writes, figs)
    if not storage.empty:
        tables_storage(storage, expressiveness, tables)
        figure_storage(storage, figs)
    if not mixed.empty:
        tot = tables_mixed(mixed, tables, mixed_ops_by_scale(results))
        figure_mixed(tot, figs)
        gap = (tables_phase_gap(reads, mixed, tables, explained=(results / "investigation").exists())
               if not reads.empty else None)
        summary_mixed(tot, tables, gap)
        tables_crossover_bracket(gap, tot, tables)
    tables_over_limit(writes, mixed, statement_timeout_s(results), tables)
    if not cons.empty:
        tables_consistency(cons, tables)
        summary_consistency(cons, tables)
    if not reads.empty:
        summary_checks(reads, tables)
        summary_lookups(reads, tables)
    if not writes.empty:
        summary_writes(writes, tables, statement_timeout_s(results))
    if not storage.empty and not load.empty:
        summary_storage(storage, expressiveness, load, tables)
    return sorted(tables.glob("*.md")) + sorted(figs.glob("*.png"))


def main(argv: list[str]) -> int:
    """python -m secureaccess.analysis [--results-dir DIR | DIR]  (default results/)"""
    args = list(argv[1:])
    if "--results-dir" in args:
        i = args.index("--results-dir")
        args = args[:i] + args[i + 1:i + 2] + args[i + 2:]
    if len(args) > 1 or any(a.startswith("-") for a in args):
        print(__doc__)
        return 2
    for path in analyze(Path(args[0]) if args else Path("results")):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
