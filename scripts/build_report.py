"""Build report/report.md from report/report_template.md and a results directory.

Purpose
    The report's text lives in the template; every number in it comes from a table that
    secureaccess.analysis (or scripts/make_report_figures.py) generated from the raw CSVs. This
    script fills the template's {{placeholders}} with cells copied verbatim from those tables,
    renders the report's tables from them, and computes the data-dependent sentences (which
    strategy is faster, where the crossover lies, which verifications were skipped), so the report
    can be rebuilt from a different results directory without editing the text.

    Battery marks: a number measured during a phase that overlapped an on-battery interval
    (power_by_phase.md, computed from results/power_events.csv) is followed by a dagger (†).

Usage
    python scripts/build_report.py [--results-dir results] [--template report/report_template.md]
                                   [--out report/report.md]
    Run `python -m secureaccess.analysis <results>` and `python scripts/make_report_figures.py
    --results <results>` first. Then check the output with scripts/check_report_numbers.py.

Known limitations
    - The template's prose (hypotheses, design, limitations) is written by hand; only numbers and
      data-dependent claims are generated. A results directory with a different set of scales,
      shapes or strategies renders, but sentences that name specific configurations may then
      describe fewer of them.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DAGGER = "†"
SCALES = ["S", "M", "L", "XL"]
SHAPES = ["shallow_wide", "deep_narrow", "cyclic", "diamond_heavy"]


# --- reading generated tables -----------------------------------------------------------------

class Table:
    """A Markdown table as written by secureaccess.analysis (cells kept as their exact strings)."""

    def __init__(self, path: Path) -> None:
        self.path = path
        lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.startswith("|")]
        cells = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines]
        self.header = cells[0]
        self.rows = [dict(zip(self.header, r)) for r in cells[2:]]

    def where(self, **eq: str) -> list[dict[str, str]]:
        return [r for r in self.rows if all(r.get(k) == v for k, v in eq.items())]

    def one(self, **eq: str) -> dict[str, str]:
        rows = self.where(**eq)
        if len(rows) != 1:
            raise KeyError(f"{self.path.name}: {len(rows)} rows match {eq}")
        return rows[0]


def num(cell: str) -> float | None:
    s = cell.replace(",", "").replace(DAGGER, "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def round_cell(cell: str, decimals: int) -> str:
    """A table cell rounded for prose (the number check accepts rounding of the source value)."""
    v = num(cell)
    return f"{v:,.{decimals}f}" if v is not None else cell


class Report:
    def __init__(self, results: Path) -> None:
        self.results = results
        self.rel = results.resolve().relative_to(ROOT).as_posix() if results.resolve().is_relative_to(ROOT) \
            else results.as_posix()
        self.tables: dict[str, Table] = {}
        power = self.t("power_by_phase")
        self.battery = {(r["scale"], r["shape"], r["phase"]) for r in power.rows if r["on_battery"] != "none"}
        # benchmark session of each configuration ("phase7" or "rerun"), from a combined directory's
        # manifest; empty for a single-session results directory
        mpath = results / "manifest.json"
        manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {}
        self.manifest = manifest
        self.session = {tag: cfg["run"] for tag, cfg in manifest.get("configurations", {}).items()}
        if len(set(self.session.values())) < 2:
            self.session = {}

    def t(self, name: str) -> Table:
        if name not in self.tables:
            self.tables[name] = Table(self.results / "tables" / f"{name}.md")
        return self.tables[name]

    def src(self, name: str, *filt: str) -> str:
        path = f"{self.rel}/tables/{name}.md"
        return f"[source: {path}{' § ' + ', '.join(filt) if filt else ''}]"

    def on_battery(self, scale: str, shape: str, phase: str) -> bool:
        """phase may name several phases ("reads|mixed"); a leading "*" means an aggregate over all
        configurations: true when any configuration had that phase on battery."""
        phases = phase.lstrip("*").split("|")
        if phase.startswith("*"):
            return any(ph == q for (_s, _h, ph) in self.battery for q in phases)
        return any((scale, shape, q) in self.battery for q in phases)

    def battery_configs(self, phase: str) -> list[str]:
        """Configurations with any of these phases on battery (for an aggregate's note)."""
        phases = phase.lstrip("*").split("|")
        return sorted({f"{s}_{h}" for (s, h, ph) in self.battery if ph in phases},
                      key=lambda t: (SCALES.index(t.split("_")[0]), t))

    def aggregate_note(self, phase: str) -> str:
        cfgs = self.battery_configs(phase)
        return (f"*Note: these totals include phases that ran partly on battery ({', '.join(cfgs)}); the "
                f"per-configuration tables mark those numbers with {DAGGER}.*" if cfgs else "")

    def mark(self, cell: str, scale: str, shape: str, phase: str | None) -> str:
        """Dagger after a measured number: a numeric cell gets one at the end; a status list such as
        "timeout=20, depth_limit=1" gets one after each count. Labels (e.g. "rep 0") are left alone.
        Aggregates over configurations (phase starting with "*") get no dagger; render() adds one
        note under the table instead."""
        if not phase or phase.startswith("*") or not self.on_battery(scale, shape, phase):
            return cell
        if num(cell) is not None:
            return cell + DAGGER
        if re.fullmatch(r"\s*\w+=[\d,]+(?:\s*,\s*\w+=[\d,]+)*\s*", cell):
            return re.sub(r"=([\d,]*\d)", lambda m: f"={m.group(1)}{DAGGER}", cell)
        return cell

    def render(self, name: str, caption: str, columns: list[str], rows: list[dict[str, str]],
               phase: Callable[[dict[str, str]], str | None] | str | None, filt: tuple[str, ...] = ()) -> str:
        """Caption (with the citation) + a Markdown table of `columns` copied from `rows`. When the
        results combine two benchmark sessions, a per-configuration table (scale and shape columns)
        gets a "session" column after "shape", taken from the manifest."""
        if self.session and "scale" in columns and "shape" in columns and "run" not in columns:
            i = columns.index("shape") + 1
            columns = columns[:i] + ["session"] + columns[i:]
            rows = [{**r, "session": self.session.get(f"{r.get('scale', '')}_{r.get('shape', '')}", "")}
                    for r in rows]
        lines = [f"{caption} {self.src(name, *filt)}", "",
                 "| " + " | ".join(columns) + " |", "|" + "|".join("---" for _ in columns) + "|"]
        aggregate: set[str] = set()
        for r in rows:
            ph = phase(r) if callable(phase) else phase
            if ph and ph.startswith("*"):
                aggregate.update(ph.lstrip("*").split("|"))
            cells = [self.mark(r.get(c, ""), r.get("scale", ""), r.get("shape", ""), ph) for c in columns]
            lines.append("| " + " | ".join(cells) + " |")
        note = self.aggregate_note("*" + "|".join(sorted(aggregate))) if aggregate else ""
        return "\n".join(lines) + (f"\n\n{note}" if note else "")


# --- the context: every placeholder ------------------------------------------------------------

def context(rep: Report) -> dict[str, str]:
    c: dict[str, str] = {"R": rep.rel, "DAGGER": DAGGER}
    t = rep.t

    # environment, profile, design
    env = {r["item"]: r["value"] for r in t("environment").rows}
    for k in ("cpu", "ram_gb", "postgresql", "python", "driver", "shared_buffers", "work_mem",
              "effective_cache_size", "random_page_cost", "jit"):
        c[f"env_{k}"] = env.get(k, "")
    c["env_cores"] = env.get("cores / logical", "")
    c["src_env"] = rep.src("environment")
    c["max_depth"] = t("design").rows[0]["value"]
    c["src_design"] = rep.src("design")
    prof = t("profile")
    c["table_profile"] = rep.render(
        "profile", "Table: the benchmark profile per scale (counts per strategy and configuration).",
        ["scale", "checks", "reps", "warmup", "lookups", "expands", "writes_per_type", "mixed_ops",
         "statement_timeout_s", "config_time_cap_s", "build_time_cap_s", "verify_max_build_s"], prof.rows, None)
    c["timeout_s"] = prof.rows[0]["statement_timeout_s"]
    c["timeout_skip_after"] = prof.rows[0]["timeout_skip_after"]
    c["verify_max_build_s"] = prof.rows[0]["verify_max_build_s"]
    c["reduced_caps"] = "; ".join(f"{r['scale']}: {r['reduced_build_caps']}" for r in prof.rows if r["reduced_build_caps"])
    c["src_profile"] = rep.src("profile")

    # tuple counts per configuration (storage summary)
    st = t("summary_storage")
    c["table_tuples"] = rep.render(
        "summary_storage", "Table: active relationship tuples loaded per configuration.",
        ["scale", "shape", "active_tuples", "tuples_MB"], st.rows, "load")

    # power
    pc = t("power_by_config")
    hit = [r for r in pc.rows if r["phases_on_battery"]]
    c["battery_configs"] = ", ".join(f"{r['scale']}_{r['shape']}" for r in hit) or "none"
    c["n_battery_configs"] = str(len(hit))
    c["n_configs"] = str(len(pc.rows))
    c["table_power"] = rep.render(
        "power_by_config", "Table: configurations with any phase on battery (minutes from the harness logs "
        "and the Windows power events).", ["scale", "shape", "start", "end", "minutes", "battery_minutes",
                                           "phases_on_battery"], hit, None)
    c["src_power_events"] = f"[source: {rep.rel}/power_events.csv]"
    c["src_power_phase"] = rep.src("power_by_phase")

    # correctness
    vt = t("verification_totals")
    reads, mixed = vt.one(phase="reads"), vt.one(phase="mixed")
    ar = am = (lambda v: v)                    # aggregates: no dagger (see vtotals_battery_note)
    c["vtotals_battery_note"] = rep.aggregate_note("*reads|mixed")
    c.update(reads_checks_run=ar(reads["checks_run"]), reads_compared=ar(reads["compared"]),
             reads_mismatches=ar(reads["mismatches"]), reads_not_compared=ar(reads["not_compared"]) or "none",
             mixed_checks_run=am(mixed["checks_run"]), mixed_compared=am(mixed["compared"]),
             mixed_mismatches=am(mixed["mismatches"]), mixed_not_compared=am(mixed["not_compared"]) or "none",
             n_verified_configs=reads["configurations"])
    c["src_vtotals"] = rep.src("verification_totals")
    ver = t("verification")
    special = [r for r in ver.rows if not r["full_state_verification"].startswith(("ok", "n/a"))]
    c["table_verification_special"] = rep.render(
        "verification", "Table: every strategy whose full-state verification did not run, and its oracle comparison.",
        ["scale", "shape", "strategy", "compared_reads", "mismatches_reads", "compared_mixed", "mismatches_mixed",
         "full_state_verification"], special, "reads|mixed")
    skipped = [r for r in special if r["full_state_verification"].startswith("skipped")]
    c["n_skipped"] = str(len(skipped))
    c["skipped_list"] = "; ".join(f"{r['scale']}_{r['shape']} ({r['strategy']})" for r in skipped) or "none"
    skipped_mism = sum(int(num(r[k]) or 0) for r in skipped for k in ("mismatches_reads", "mismatches_mixed"))
    c["skipped_mismatch_sentence"] = (
        "In each of these configurations every benchmarked check, in the reads and the mixed phases, still "
        "matched its oracle label (no mismatches in the table)." if skipped_mism == 0 else
        "Some benchmarked checks in these configurations did NOT match the oracle (see the table).")
    all_mism = sum(int(num(r[k]) or 0) for r in ver.rows for k in ("mismatches_reads", "mismatches_mixed") if r.get(k))
    c["mismatch_sentence"] = ("No benchmarked check disagreed with the oracle." if all_mism == 0 else
                              "Some benchmarked checks disagreed with the oracle; see verification.md.")

    # status totals
    stt = t("status_totals")
    c["table_status"] = rep.render(
        "status_totals", "Table: every recorded operation by phase and status, all configurations.",
        stt.header, stt.rows, lambda r: "*" + r["phase"].split(":")[0])

    # checks
    sc = t("summary_checks")
    c["table_checks"] = rep.render(
        "summary_checks", "Table: median (p50) and p99 check latency in ms; A = recursive CTE, B = closure, "
        "C = RBAC; ratios of the medians.",
        ["scale", "shape", "A_p50_ms", "B_p50_ms", "C_p50_ms", "A_p99_ms", "B_p99_ms", "C_p99_ms", "A_over_B_p50",
         "A_over_C_p50", "C_over_B_p50", "A_not_ok"], sc.rows, "reads")

    def span(table: Table, col: str, rows: list[dict[str, str]] | None = None, phase: str | None = None,
             decimals: int | None = None) -> tuple[str, str]:
        rs = [r for r in (rows if rows is not None else table.rows) if num(r.get(col, "")) is not None]
        lo = min(rs, key=lambda r: num(r[col]) or 0.0)
        hi = max(rs, key=lambda r: num(r[col]) or 0.0)

        def fmt(r: dict[str, str]) -> str:
            v = r[col] if decimals is None else round_cell(r[col], decimals)
            return rep.mark(v, r.get("scale", ""), r.get("shape", ""), phase)
        return fmt(lo), fmt(hi)

    c["AB_lo"], c["AB_hi"] = span(sc, "A_over_B_p50", phase="reads")
    c["AC_lo"], c["AC_hi"] = span(sc, "A_over_C_p50", phase="reads")
    c["CB_lo"], c["CB_hi"] = span(sc, "C_over_B_p50", phase="reads")
    slower = all((num(r["A_p50_ms"]) or 0) > max(v for v in (num(r["B_p50_ms"]), num(r["C_p50_ms"])) if v is not None)
                 for r in sc.rows if num(r["B_p50_ms"]) is not None or num(r["C_p50_ms"]) is not None)
    c["checks_order_sentence"] = (
        "At every configuration where B or C was built, A's median check is slower than both." if slower else
        "A's median check is not the slowest at every configuration; see the table.")
    worst = max((r for r in sc.rows), key=lambda r: num(r["A_p99_ms"]) or 0.0)
    c["A_p99_worst"] = rep.mark(worst["A_p99_ms"], worst["scale"], worst["shape"], "reads")
    c["A_p99_worst_cfg"] = f"{worst['scale']}_{worst['shape']}"
    c["src_checks"] = rep.src("summary_checks")
    dl = [r for r in sc.rows if (num(r["A_not_ok"]) or 0) > 0]
    c["depth_limit_sentence"] = ("; ".join(
        f"at {r['scale']}_{r['shape']}, {rep.mark(r['A_not_ok'], r['scale'], r['shape'], 'reads')} of A's checks "
        f"returned no answer (deepest realized ALLOW path: {r['max_allow_depth']} tuple edges)" for r in dl)
        or "no check hit A's depth limit")
    c["src_checks_dl"] = rep.src("summary_checks")

    # figure 3 values (scale M)
    fv = ROOT / "report" / "figures" / "fig3_check_latency_values.csv"
    c["src_fig3"] = "[source: report/figures/fig3_check_latency_values.csv]"
    vals = [ln.split(",") for ln in fv.read_text(encoding="utf-8").splitlines()[1:] if ln.strip()]

    def frange(strategy: str, shape: str | None, kind: str) -> tuple[str, str]:
        xs = [float(v[4]) for v in vals if v[1] == strategy and (shape is None or v[0] == shape)
              and ((v[2] == "deny") == (kind == "deny"))]
        return (f"{min(xs):.3f}", f"{max(xs):.3f}") if xs else ("", "")
    bc = [float(v[4]) for v in vals if v[1] in ("rebac_closure", "rbac")]
    fig3_batt = rep.on_battery("M", "cyclic", "reads")
    d = DAGGER if fig3_batt else ""
    c["fig3_bc_lo"], c["fig3_bc_hi"] = f"{min(bc):.3f}{d}", f"{max(bc):.3f}{d}"   # the range includes M_cyclic
    c["fig3_cyc_allow_lo"], c["fig3_cyc_allow_hi"] = (x + d for x in frange("rebac_cte", "cyclic", "allow"))
    c["fig3_cyc_deny"] = frange("rebac_cte", "cyclic", "deny")[0] + d
    noncyc = [float(v[4]) for v in vals if v[1] == "rebac_cte" and v[0] != "cyclic"]
    c["fig3_a_noncyc_lo"], c["fig3_a_noncyc_hi"] = f"{min(noncyc):.3f}", f"{max(noncyc):.3f}"

    # lookups and expands
    lk = t("summary_lookups")
    for op in ("lookup", "expand"):
        rows = lk.where(op=op)
        c[f"table_{op}"] = rep.render(
            "summary_lookups", f"Table: {op} latency in ms (median, p99), A's operations without an answer, and the "
            "mean result size.", ["op", "scale", "shape", "A_p50_ms", "B_p50_ms", "C_p50_ms", "A_p99_ms", "A_over_B_p50",
                                  "A_over_C_p50", "A_not_ok", "mean_result_size"], rows, "reads", (op,))
        c[f"{op}_AB_lo"], c[f"{op}_AB_hi"] = span(lk, "A_over_B_p50", rows, "reads")
    c["src_lookups"] = rep.src("summary_lookups")
    la = t("lookups_expands")
    xl = la.where(op="lookup", scale="XL", shape="cyclic", strategy="rebac_cte")
    c["xl_cyclic_lookup_statuses"] = (rep.mark(xl[0]["statuses"], "XL", "cyclic", "reads") if xl else "n/a")
    c["src_lookups_detail"] = rep.src("lookups_expands", "lookup", "XL", "cyclic")

    # writes
    sw = t("summary_writes")
    c["table_writes_M"] = rep.render(
        "summary_writes", "Table: median write latency (ms) at scale M, the 'do' half of each pair, and the mean "
        "derived rows written per completed write.",
        ["scale", "shape", "op_type", "A_p50_ms", "B_p50_ms", "C_p50_ms", "B_mean_derived_rows",
         "C_mean_derived_rows", "B_not_ok", "C_not_ok"], sw.where(scale="M"), "writes", ("M",))
    for k, col in (("A", "A_p50_ms"), ("B", "B_p50_ms"), ("C", "C_p50_ms")):
        c[f"w{k}_lo"], c[f"w{k}_hi"] = span(sw, col, phase="writes")
    a_fastest = all((num(r["A_p50_ms"]) or 0) < min(v for v in (num(r["B_p50_ms"]), num(r["C_p50_ms"])) if v is not None)
                    for r in sw.rows if num(r["B_p50_ms"]) is not None or num(r["C_p50_ms"]) is not None)
    c["writes_order_sentence"] = (
        "A's median write is the fastest of the three at every configuration and write type." if a_fastest else
        "A's median write is not the fastest everywhere; see summary_writes.md.")
    c["src_writes"] = rep.src("summary_writes")
    rm = sw.where(scale="L", shape="cyclic", op_type="remove_member")
    if rm:
        c["rbac_rm_L_cyclic_p50"] = rep.mark(rm[0]["C_p50_ms"], "L", "cyclic", "writes")
        c["rbac_rm_L_cyclic_rows"] = rep.mark(rm[0]["C_mean_derived_rows"], "L", "cyclic", "writes")
    rmM = sw.where(scale="M", shape="cyclic", op_type="remove_member")
    if rmM:
        c["rbac_rm_M_cyclic_p50"] = rep.mark(rmM[0]["C_p50_ms"], "M", "cyclic", "writes")
        c["rbac_rm_M_cyclic_rows"] = rep.mark(rmM[0]["C_mean_derived_rows"], "M", "cyclic", "writes")
    c["src_writes_L_cyclic_rm"] = rep.src("summary_writes", "L", "cyclic", "remove_member")
    c["src_writes_M_cyclic_rm"] = rep.src("summary_writes", "M", "cyclic", "remove_member")

    # over_limit and undo retries
    olt = t("over_limit_totals")
    c["table_over_limit_totals"] = rep.render(
        "over_limit_totals", "Table: writes labelled over_limit, per strategy.",
        ["strategy", "completed", "over_limit", "after_undo_retry"], olt.rows, "*writes|mixed")
    total_row = olt.one(strategy="all")
    c["over_limit_total"] = total_row["over_limit"]
    c["over_limit_after"] = total_row["after_undo_retry"]
    c["over_limit_all_after"] = "all" if total_row["over_limit"] == total_row["after_undo_retry"] else "not all"
    no_a = not any(r["strategy"] == "rebac_cte" for r in olt.rows)
    c["over_limit_a_sentence"] = ("No Strategy A write exceeded the limit." if no_a else
                                  "Some Strategy A writes exceeded the limit too.")
    ols = t("over_limit_summary")
    c["table_over_limit"] = rep.render(
        "over_limit_summary", "Table: over_limit writes per configuration, strategy, write type and phase.",
        ["scale", "shape", "strategy", "op_type", "source_phase", "completed", "over_limit", "after_undo_retry",
         "max_seconds"], ols.rows, lambda r: r["source_phase"])
    ur = t("undo_retries")
    c["n_undo_retries"] = str(len(ur.rows))
    c["table_undo_retries"] = rep.render(
        "undo_retries", "Table: every undo that failed and was retried without a timeout.",
        ["scale", "shape", "strategy", "source_phase", "connection", "op_type", "label", "seconds"], ur.rows,
        lambda r: r["source_phase"])
    c["src_over_limit"] = rep.src("over_limit_totals")
    c["src_undo"] = rep.src("undo_retries")
    timeouts = t("status_totals").one(phase="writes")
    c["write_timeouts"] = timeouts.get("timeout", "") or "0"
    c["writes_battery_note"] = rep.aggregate_note("*writes|mixed")
    c["src_status_writes"] = rep.src("status_totals", "writes")

    # storage and builds
    c["table_storage"] = rep.render(
        "summary_storage", "Table: derived-state size (MB, heap + indexes) and build time (s) per configuration.",
        ["scale", "shape", "tuples_MB", "closure_rows", "closure_MB", "closure_rows_per_tuple", "closure_build_s",
         "rbac_assignments", "rbac_MB", "rbac_build_s", "not_built"], st.rows, "load")
    c["rpt_lo"], c["rpt_hi"] = span(st, "closure_rows_per_tuple", phase="load")
    c["src_storage"] = rep.src("summary_storage")
    biggest = max((r for r in st.rows if num(r["closure_MB"]) is not None), key=lambda r: num(r["closure_MB"]) or 0.0)
    c["closure_MB_max"] = rep.mark(biggest["closure_MB"], biggest["scale"], biggest["shape"], "load")
    c["closure_MB_max_tuples"] = rep.mark(biggest["tuples_MB"], biggest["scale"], biggest["shape"], "load")
    c["closure_MB_max_cfg"] = f"{biggest['scale']}_{biggest['shape']}"
    c["src_storage_max"] = rep.src("summary_storage", biggest["scale"], biggest["shape"])

    # infeasible
    inf = t("infeasible")
    c["table_infeasible"] = rep.render(
        "infeasible", "Table: every capped build and configuration, with its measured progress.",
        ["scale", "shape", "scope", "strategy", "phase", "reason", "config_elapsed_s", "build_elapsed_s", "cap_kind",
         "rows_built", "rows_per_s", "rows_staged"], inf.rows,
        lambda r: "load" if r["phase"] == "build" else r["phase"])
    c["n_infeasible_builds"] = str(sum(1 for r in inf.rows if r["scope"] == "strategy"))
    c["n_infeasible_configs"] = str(sum(1 for r in inf.rows if r["scope"] == "config"))

    # mixed, phase gap, crossover
    pg = t("phase_gap")
    a_rows = pg.where(strategy="rebac_cte")
    o_rows = [r for r in pg.rows if r["strategy"] != "rebac_cte"]
    c["gapA_lo"], c["gapA_hi"] = span(pg, "reads_over_mixed", a_rows, "reads|mixed", 1)
    c["gapO_lo"], c["gapO_hi"] = span(pg, "reads_over_mixed", o_rows, "reads|mixed", 1)
    c["table_gap"] = rep.render(
        "phase_gap", "Table: Strategy A's median check latency (ms) on the same checks in the reads and mixed phases.",
        ["scale", "shape", "strategy", "checks", "reads_median_ms", "mixed_median_ms", "reads_over_mixed"], a_rows,
        "reads|mixed")
    c["src_gap"] = rep.src("phase_gap")
    batt_gap = [f"{r['scale']}_{r['shape']}" for r in a_rows
                if rep.on_battery(r["scale"], r["shape"], "reads") or rep.on_battery(r["scale"], r["shape"], "mixed")]
    c["gap_battery_note"] = (", ".join(batt_gap) or "none")
    cb = t("crossover_bracket")
    ratio_cols = [h for h in cb.header if h.endswith(":1")]
    c["table_crossover"] = rep.render(
        "crossover_bracket", "Table: per configuration, which strategy is fastest at each read:write ratio, and "
        "between which ratios A becomes the fastest.", ["scale", "shape", *ratio_cols, "measured", "conservative",
                                                         "A_reads_over_mixed"], cb.rows, "reads|mixed")
    cons = [r["conservative"] for r in cb.rows]
    comparable = [r for r in cb.rows if not r["conservative"].startswith("n/a")]
    common = max(set(r["conservative"] for r in comparable), key=lambda v: sum(x["conservative"] == v for x in comparable)) \
        if comparable else "n/a"
    c["cross_common"] = common
    cbs = t("crossover_bracket_summary")
    hit_common = cbs.where(bracket_kind="conservative", bracket=common)
    c["n_cross_common"] = hit_common[0]["configurations"] if hit_common else "0"
    c["src_cross_summary"] = rep.src("crossover_bracket_summary", "conservative")
    c["table_cross_summary"] = rep.render(
        "crossover_bracket_summary", "Table: how many configurations fall in each crossover bracket.",
        ["bracket_kind", "bracket", "configurations", "which"], cbs.rows, "*mixed")
    c["cross_exceptions"] = "; ".join(f"{r['scale']}_{r['shape']}: {r['conservative']}" for r in comparable
                                      if r["conservative"] != common) or "none"
    c["cross_na"] = ", ".join(f"{r['scale']}_{r['shape']}" for r in cb.rows if r["conservative"].startswith("n/a")) or "none"
    within = [r for r in cb.rows if any(r.get(h) == "A within gap" for h in ratio_cols)]
    c["n_within_gap"] = str(len(within))
    within_ratios = sorted({h for r in cb.rows for h in ratio_cols if r.get(h) == "A within gap"},
                           key=lambda h: -int(h.split(":")[0]))
    c["within_gap_ratios"] = ", ".join(within_ratios) or "none"
    robust_ratios = sorted({h for r in cb.rows for h in ratio_cols if r.get(h) == "A robust"},
                           key=lambda h: -int(h.split(":")[0]))
    c["robust_ratios"] = ", ".join(robust_ratios) or "none"
    c["src_cross"] = rep.src("crossover_bracket")
    sm = t("summary_mixed")
    ex = sm.where(scale="M", shape="shallow_wide")
    c["table_mixed_M_shallow"] = rep.render(
        "summary_mixed", "Table: total time (s) of each mixed sequence at M_shallow_wide, complete sequences only.",
        ["scale", "shape", "ratio", "A_total_s", "B_total_s", "C_total_s", "order", "margin", "A_reads_over_mixed",
         "A_win_exceeds_A_gap"], ex, "mixed", ("M", "shallow_wide"))
    c["mixed_ops_list"] = ", ".join(f"{r['scale']} {r['mixed_ops']}" for r in prof.rows)

    # consistency
    co = t("summary_consistency")
    per_cfg = t("consistency")

    def cons_phase(r: dict[str, str]) -> str | None:
        cfgs = {(x["scale"], x["shape"]) for x in per_cfg.where(strategy=r["strategy"], isolation=r["isolation"])}
        return "consistency" if any(rep.on_battery(s, h, "consistency") for s, h in cfgs) else None

    lines = [{**r, "scale": "", "shape": ""} for r in co.rows]
    cons_batt = any(cons_phase(r) for r in co.rows)
    hdr = ["strategy", "isolation", "configurations", "checks_started_after_commit", "allow_after_commit",
           "max_first_deny_after_commit_ms", "new_transaction_allow", "not_ok"]
    c["table_consistency"] = rep.render(
        "summary_consistency", "Table: the consistency experiment, summed over the configurations where it ran.",
        hdr, lines, "*consistency" if cons_batt else None)
    rc_zero = all(num(r["allow_after_commit"]) == 0 for r in co.where(isolation="read committed"))
    rr_all = all(r["allow_after_commit"] == r["checks_started_after_commit"] for r in co.where(isolation="repeatable read"))
    c["consistency_sentence"] = (
        ("Under READ COMMITTED, no check that started after the revocation committed returned ALLOW, for any "
         "strategy. " if rc_zero else "Under READ COMMITTED some checks after the commit still returned ALLOW. ")
        + ("Under REPEATABLE READ, every such check returned ALLOW: the reader keeps the snapshot of its "
           "transaction's first statement." if rr_all else
           "Under REPEATABLE READ not every check after the commit returned ALLOW."))
    v2_context(rep, c)
    return c


def v2_context(rep: Report, c: dict[str, str]) -> None:
    """report-v2: provenance of a combined results directory, the timeout reclassification, the
    Strategy A plan-cache investigation and the crossover per plan mode."""
    t = rep.t
    tables_dir = rep.results / "tables"
    manifest_path = rep.results / "manifest.json"
    import json
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    if (tables_dir / "provenance.md").exists():
        pv = t("provenance")
        c["table_provenance"] = rep.render(
            "provenance", "Table: where each configuration's results come from.",
            ["configuration", "run", "source", "status", "harness_commit", "harness"], pv.rows, None)
        rerun = [r["configuration"] for r in pv.rows if r["run"] == "rerun"]
        c["rerun_configs"] = ", ".join(rerun) or "none"
    else:
        c["table_provenance"] = "*All configurations come from one run (no manifest).*"
        c["rerun_configs"] = "none"
    c["reclassified"] = "yes" if manifest.get("reclassify_over_limit_writes") else "no"
    olt = t("over_limit_totals")
    c["reclassified_total"] = olt.one(strategy="all")["over_limit"]
    c["reclass_sentence"] = (
        "In this report every completed write whose client-side time exceeded the limit is counted as a "
        "timeout, in every configuration alike (reclassified), so the write results of the Phase 7 "
        "configurations and of the re-run are comparable; their raw durations are kept in the over_limit "
        "tables below." if manifest.get("reclassify_over_limit_writes") else
        "These writes are reported as completed (status ok), with their full latency, and labelled over_limit.")

    # investigation
    inv = tables_dir / "investigation.md"
    if inv.exists():
        ip = t("investigation")
        cfg = ip.rows[0]
        tag = f"{cfg['scale']}_{cfg['shape']}"
        c["inv_cfg"] = tag
        step = {r["step"]: r for r in ip.rows}
        for k in ("P1_rotated", "P2_rotated", "P3_A_alone", "P4_rotated", "P5_rotated", "P6_A_alone", "mixed_A",
                  "P7_rotated", "P8_A_alone"):
            c[f"inv_{k}"] = step[k]["A_mixed_checks_ms"]
        c["inv_P2_over_P1"] = step["P2_rotated"]["A_over_P1"]
        bc = [num(r[k]) for r in ip.rows for k in ("B_median_ms", "C_median_ms") if num(r[k]) is not None]
        c["inv_bc_lo"] = f"{min(bc):.3f}" if bc else ""
        c["inv_bc_hi"] = f"{max(bc):.3f}" if bc else ""
        c["table_investigation"] = rep.render(
            "investigation", f"Table: the three candidate causes at {tag} (median check latency, ms; same checks).",
            ["step", "A_median_ms", "B_median_ms", "C_median_ms", "A_mixed_checks_ms", "A_over_P1"], ip.rows, None)
        c["src_inv"] = rep.src("investigation")
        st = t("investigation_state")
        sr = {r["step"]: r for r in st.rows}
        for k in sr:
            c[f"st_{k}"] = sr[k]["A_median_ms"]
            c[f"st_{k}_vis"] = f"{sr[k]['relallvisible']} of {sr[k]['relpages']}"
        c["table_inv_state"] = rep.render(
            "investigation_state", "Table: VACUUM versus ANALYZE (A alone; median check latency, ms; the tuple "
            "table's pages and all-visible pages).",
            ["step", "preceded_by", "A_median_ms", "relpages", "relallvisible", "n_dead_tup"], st.rows, None)
        c["src_inv_state"] = rep.src("investigation_state")
        pc = t("investigation_plancache")
        av = next(r for r in pc.rows if r["state"].startswith("after VACUUM"))
        aw = next(r for r in pc.rows if r["state"] == "after writes")
        for pre, r in (("pc_vis", av), ("pc_wr", aw)):
            for k in ("auto_ms", "generic_ms", "custom_ms", "jit_off_ms", "custom_over_generic"):
                c[f"{pre}_{k}"] = r[k]
        c["table_inv_plancache"] = rep.render(
            "investigation_plancache", "Table: plan reuse versus re-planning (A alone; median check latency, ms).",
            ["state", "auto_ms", "generic_ms", "custom_ms", "jit_off_ms", "custom_over_generic"], pc.rows, None)
        c["src_inv_pc"] = rep.src("investigation_plancache")
        c["inv_raw"] = f"{rep.rel}/investigation/"
    # crossover per plan mode (crossover_bracket_summary)
    cbs = t("crossover_bracket_summary")

    def brackets(kind: str, lists: bool = True) -> str:
        """Prose for one bracket kind: the "between" brackets first (the ratios where A becomes the
        fastest), then configurations where A is fastest at no ratio, then those not comparable."""
        rows = cbs.where(bracket_kind=kind)

        def n(r: dict[str, str], first: bool) -> str:
            k = r["configurations"]
            word = (" configuration" if k == "1" else " configurations") if first else ""
            return f"{k}{word}" + (f" ({r['which']})" if lists else "")
        between = [r for r in rows if r["bracket"].startswith("between")]
        parts = [" and ".join(f"{r['bracket']} in {n(r, i == 0)}" for i, r in enumerate(between))]
        for r in rows:
            if r["bracket"].startswith("A fastest at no ratio"):
                parts.append(f"A is the fastest at no ratio in {n(r, True)}")
            elif r["bracket"].startswith("n/a"):
                parts.append(f"{n(r, True)} cannot be compared (fewer than two strategies completed)")
        return "; ".join(p for p in parts if p)
    c["cross_reuse_list"] = brackets("measured")
    c["cross_replan_list"] = brackets("conservative")
    c["cross_reuse_short"] = brackets("measured", lists=False)
    c["cross_replan_short"] = brackets("conservative", lists=False)
    c["src_cross_measured"] = rep.src("crossover_bracket_summary", "measured")
    c["src_cross_conservative"] = rep.src("crossover_bracket_summary", "conservative")
    session_context(rep, c)


def session_context(rep: Report, c: dict[str, str]) -> None:
    """report-v2.1: the session-to-session limitation. Compares a configuration measured in both
    sessions (Phase 7 in the base directory, the re-run in this one), cell by cell from the two
    directories' generated tables."""
    c["session_note"] = ""
    c["session_limitation"] = ""
    if not rep.session:
        return
    confs = rep.manifest["configurations"]
    rerun = [t for t, v in confs.items() if v["run"] == "rerun"]
    base_dir = ROOT / next(v["source"] for v in confs.values() if v["run"] != "rerun")
    base_rel = base_dir.resolve().relative_to(ROOT).as_posix()

    def tb(d: Path, name: str) -> Table:
        return Table(d / "tables" / f"{name}.md")

    def cite(rel: str, name: str, *filt: str) -> str:
        return f"[source: {rel}/tables/{name}.md{' § ' + ', '.join(filt) if filt else ''}]"
    here = rep.results

    def order(row: dict[str, str]) -> list[str]:
        v = {k: num(row[f"{k}_p50_ms"]) for k in ("A", "B", "C")}
        return sorted((k for k in v if v[k] is not None), key=lambda k: v[k])  # type: ignore[arg-type,return-value]
    same_order = all(order(tb(base_dir, "summary_checks").one(scale=t.split("_", 1)[0], shape=t.split("_", 1)[1]))
                     == order(tb(here, "summary_checks").one(scale=t.split("_", 1)[0], shape=t.split("_", 1)[1]))
                     for t in rerun)
    cb_base, cb_here = tb(base_dir, "crossover_bracket"), tb(here, "crossover_bracket")
    moved = []
    for t in rerun:
        s, h = t.split("_", 1)
        a, b = cb_base.one(scale=s, shape=h)["measured"], cb_here.one(scale=s, shape=h)["measured"]
        if a != b:
            moved.append(f"at {t} from \"{a}\" to \"{b}\" {cite(base_rel, 'crossover_bracket', s, h)} "
                         f"{rep.src('crossover_bracket', s, h)}")
    # the example: a re-run configuration where all three strategies completed in both sessions
    ex = next((t for t in rerun if all(
        num(tb(d, "summary_checks").one(scale=t.split("_", 1)[0], shape=t.split("_", 1)[1])[f"{k}_p50_ms"]) is not None
        for d in (base_dir, here) for k in ("A", "B", "C"))), None)
    c["session_note"] = (" The configurations therefore come from two benchmark sessions; the session column of "
                         "the per-configuration tables says which (phase7 or rerun).")
    text = ("- **Session-to-session variance.** The results come from two benchmark sessions, Phase 7 and the "
            "re-run (the session column of the per-configuration tables). Within a configuration all three "
            "strategies ran in the same session, interleaved in rotated blocks, so they were measured under the "
            "same conditions. Absolute latencies compared across configurations from different sessions may "
            "differ by more than the effects being compared.")
    if ex:
        s, h = ex.split("_", 1)
        b0, b1 = tb(base_dir, "summary_checks").one(scale=s, shape=h), tb(here, "summary_checks").one(scale=s, shape=h)
        st0, st1 = tb(base_dir, "summary_storage").one(scale=s, shape=h), tb(here, "summary_storage").one(scale=s, shape=h)
        p0 = {r["phase"]: r for r in tb(base_dir, "power_by_phase").where(scale=s, shape=h)}
        p1 = {r["phase"]: r for r in tb(here, "power_by_phase").where(scale=s, shape=h)}
        load_mains = p0["load"]["on_battery"] == "none" and p1["load"]["on_battery"] == "none"
        text += (f" {ex}, measured in both sessions, shows the size of the difference. Its closure build took "
                 f"{st0['closure_build_s']} s in Phase 7 {cite(base_rel, 'summary_storage', s, h)} and "
                 f"{st1['closure_build_s']} s in the re-run {rep.src('summary_storage', s, h)}"
                 + (f", in a load phase that ran wholly on mains power in both sessions "
                    f"{cite(base_rel, 'power_by_phase', s, h, 'load')} {rep.src('power_by_phase', s, h, 'load')}"
                    if load_mains else "") + ". "
                 f"Its median checks took {b0['A_p50_ms']}, {b0['B_p50_ms']} and {b0['C_p50_ms']} ms (A, B, C) in "
                 f"Phase 7 {cite(base_rel, 'summary_checks', s, h)} and {b1['A_p50_ms']}, {b1['B_p50_ms']} and "
                 f"{b1['C_p50_ms']} ms in the re-run {rep.src('summary_checks', s, h)}; the Phase 7 reads phase "
                 f"ran {p0['reads']['battery_minutes']} of its {p0['reads']['minutes']} minutes on battery "
                 f"{cite(base_rel, 'power_by_phase', s, h, 'reads')}. The difference was not the same for every "
                 f"strategy: C's median over B's was {b0['C_over_B_p50']} and {b1['C_over_B_p50']}, A's over B's "
                 f"{b0['A_over_B_p50']} and {b1['A_over_B_p50']} "
                 f"{cite(base_rel, 'summary_checks', s, h)} {rep.src('summary_checks', s, h)}, so even ratios "
                 f"between strategies can shift between sessions.")
    text += (" In every re-run configuration the strategies' median checks kept the same order in both sessions"
             if same_order else " The order of the strategies' median checks changed in at least one re-run configuration")
    text += ("; the measured mixed-phase crossover changed " + "; ".join(moved) + "." if moved else ".")
    c["session_limitation"] = text


def verdicts(rep: Report, c: dict[str, str]) -> None:
    """Hypothesis verdicts and data-dependent sentences for the findings, discussion and conclusion."""
    t = rep.t
    st, cb, co = t("summary_storage"), t("crossover_bracket"), t("summary_consistency")
    c["h1_verdict"] = "H1 holds" if c["checks_order_sentence"].startswith("At every") else "H1 does not hold as stated"
    c["h2_verdict"] = ("H2 holds" if c["writes_order_sentence"].startswith("A's median write is the fastest")
                       else "H2 does not hold as stated")
    rpt = [num(r["closure_rows_per_tuple"]) for r in st.rows if num(r["closure_rows_per_tuple"]) is not None]
    c["h3_verdict"] = "H3 holds" if rpt and min(v for v in rpt if v is not None) > 1 else "H3 does not hold as stated"
    ratio_cols = [h for h in cb.header if h.endswith(":1")]
    robust = any(r.get(h) == "A robust" for r in cb.rows for h in ratio_cols)
    c["h4_verdict"] = "H4 holds, as a range" if robust else "H4 is not supported"
    rc_zero = all(num(r["allow_after_commit"]) == 0 for r in co.where(isolation="read committed"))
    rr_all = all(r["allow_after_commit"] == r["checks_started_after_commit"] for r in co.where(isolation="repeatable read"))
    c["h5_verdict"] = "H5 holds" if rc_zero and rr_all else "H5 does not hold as stated"
    high = [h for h in ratio_cols if int(h.split(":")[0]) >= 100]
    others_win_high = all(r.get(h) in ("other", "n/a", "") for r in cb.rows for h in high)
    c["high_ratio_sentence"] = (
        f"At {' and '.join(high)}, B or C is the fastest strategy in every configuration where at least two "
        "strategies completed." if others_win_high else
        f"At {' and '.join(high)}, A is the fastest strategy in some configurations (see the table).")
    inf = t("infeasible")
    c["infeasible_builds_list"] = "; ".join(f"{r['strategy']} at {r['scale']}_{r['shape']}" for r in inf.rows
                                            if r["scope"] == "strategy") or "none"
    c["infeasible_configs_list"] = "; ".join(f"{r['scale']}_{r['shape']} ({r['phase']})" for r in inf.rows
                                             if r["scope"] == "config") or "none"
    no_robust_cyclic = [f"{r['scale']}_{r['shape']}" for r in cb.rows
                        if r["shape"] == "cyclic" and r["conservative"] == "A fastest at no ratio"]
    c["cyclic_sentence"] = (f"A has no robust win on the cyclic shape at {', '.join(no_robust_cyclic)}."
                            if no_robust_cyclic else "A has robust wins on the cyclic shape too.")
    c["src_infeasible"] = rep.src("infeasible")


def render(template: str, ctx: dict[str, str]) -> str:
    missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", template)) - set(ctx))
    if missing:
        raise KeyError(f"template placeholders without a value: {missing}")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: ctx[m.group(1)], template)


def main(argv: list[str]) -> int:
    def arg(name: str, default: str) -> Path:
        return Path(argv[argv.index(name) + 1]) if name in argv else Path(default)
    results = arg("--results-dir", "") if "--results-dir" in argv else arg("--results", "results")
    template = arg("--template", "report/report_template.md")
    out = arg("--out", "report/report.md")
    if not results.is_absolute():
        results = (ROOT / results)
    rep = Report(results)
    ctx = context(rep)
    verdicts(rep, ctx)
    text = render((ROOT / template if not template.is_absolute() else template).read_text(encoding="utf-8"), ctx)
    (ROOT / out if not out.is_absolute() else out).write_text(text, encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
