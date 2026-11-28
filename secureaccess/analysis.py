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

Usage:  python -m secureaccess.analysis <results-directory>

Known limitations:
- Percentiles of a strategy whose operations partly timed out describe only the
  completed operations; the status counts show how many did not complete.
"""

from __future__ import annotations

import json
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
        write_table(out, "expressiveness", "Expressiveness: what each derived representation needs", [
            "rbac_*: rbac.stats() right after rbac.rebuild() (canonical catalogue).",
        ], piv)


def mixed_ops_by_scale(results: Path) -> dict[str, int]:
    """The profile's mixed_ops per scale, from env.json (base value plus scale overrides)."""
    env_path = results / "env.json"
    if not env_path.exists():
        return {}
    profile = json.loads(env_path.read_text(encoding="utf-8")).get("profile", {})
    base = profile.get("mixed_ops")
    over = profile.get("scale_overrides", {})
    return {s: int(over.get(s, {}).get("mixed_ops", base)) for s in SCALE_ORDER if base is not None}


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
    write_table(out, "verification", "Correctness evidence", [
        "compared: completed checks whose answer was compared with the oracle's label "
        "(mixed phase: the label for the state the check ran on, including a pending write).",
        "mismatches: compared checks whose answer differed from the oracle's.",
        "not_compared: checks that returned no answer, by status (depth_limit = Strategy A's documented "
        "max-depth error; the result is indeterminate, not wrong).",
        "full_state_verification: diff() of the stored derived state against a full recomputation, "
        "after all phases; skipped where the build took longer than the profile's verify_max_build_s.",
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
    storage, expressiveness = load_all(results, "storage"), load_all(results, "expressiveness")
    load = load_all(results, "load")
    table_environment(results, tables)
    infeasible = load_all(results, "infeasible")
    tables_infeasible(infeasible, tables)
    tables_verification(reads, mixed, load_all(results, "verify"), infeasible, tables)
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
        figure_mixed(tables_mixed(mixed, tables, mixed_ops_by_scale(results)), figs)
    if not cons.empty:
        tables_consistency(cons, tables)
    return sorted(tables.glob("*.md")) + sorted(figs.glob("*.png"))


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    for path in analyze(Path(argv[1])):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
