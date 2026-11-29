"""Draw the three report figures (Assignment 10) into report/figures/.

Purpose:
  fig1_architecture.png  - concept: shared tuple store, three strategies, one interface, oracle.
  fig2_seed_check.png    - concept: how the seed graph resolves `viewer` on Document 101.
  fig3_check_latency.png - result: check latency vs. path depth at scale M, read from
                           results/raw/M_<shape>/reads.csv.gz (Phase 7; no other input).

Known limitations:
- Figures 1 and 2 are hand-laid-out diagrams. Figure 2 mirrors SEED_TUPLES in
  secureaccess/seed.py; its verdicts are the ones asserted by
  tests/test_oracle_seed_db.py, not computed here.
- Figure 3 uses the Phase 7 run at scale M, the largest scale at which all three
  strategies were built for every shape (results/tables/infeasible.md). Its plotted
  medians are written to fig3_check_latency_values.csv for the report's number check.
- Uses only the standard library and matplotlib (no pandas), because Windows
  Smart App Control has intermittently blocked compiled pandas modules here.
"""

from __future__ import annotations

import csv
import gzip
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "figures"
RAW = ROOT / "results" / "raw"       # replaced by --results
SCALE = "M"

# One color per strategy, used consistently in every figure.
COLORS = {"rebac_cte": "#2f6db5", "rebac_closure": "#d9822b", "rbac": "#3a9a5b"}
LABELS = {
    "rebac_cte": "A: Recursive CTE",
    "rebac_closure": "B: Closure table",
    "rbac": "C: RBAC baseline",
}
INK = "#222222"
MUTED = "#666666"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "savefig.dpi": 200})


# ---------------------------------------------------------------- helpers
def box(ax, x, y, w, h, text, *, fc="#ffffff", ec=INK, lw=1.2, size=10, weight="normal",
        color=INK, ha="center", style="round,pad=0.02,rounding_size=0.03"):
    """Rounded box with centred (or left-aligned) text, in axes data coordinates."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=style, fc=fc, ec=ec, lw=lw))
    tx = x + w / 2 if ha == "center" else x + 0.015
    ax.text(tx, y + h / 2, text, ha=ha, va="center", fontsize=size, weight=weight,
            color=color, wrap=False, linespacing=1.35)


def arrow(ax, p, q, *, color=INK, lw=1.3, style="-|>", ls="-", rad=0.0, ms=12):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=ms, color=color,
                                 lw=lw, linestyle=ls, connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=2, shrinkB=2))


# ---------------------------------------------------------------- figure 1
def fig1_architecture(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(12, 8.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Top: clients, then the common interface.
    box(ax, 0.29, 0.915, 0.42, 0.07,
        "Tests (hand-built + Hypothesis)  ·  Benchmark harness", fc="#f3f3f3", size=9.5)
    box(ax, 0.03, 0.79, 0.94, 0.085,
        "Common interface (one Python adapter per strategy)\n"
        "check · lookup · expand · grant · revoke · add/remove member · move",
        fc="#fff7e0", ec="#b08a00", weight="bold", size=10)
    arrow(ax, (0.5, 0.915), (0.5, 0.875))

    # Middle: the three strategies.
    cols = [
        ("rebac_cte", 0.03, "Schema rebac_cte",
         "Evaluate at check time.\n"
         "Recursive CTE walks tuples,\n"
         "driven by the rewrite rules.\n"
         "Cycle-safe, depth limit 32.\n"
         "Also answers check_at(t)\n(historical state)."),
        ("rebac_closure", 0.355, "Schema rebac_closure",
         "Precompute effective access.\n"
         "closure(user, permission, object)\n"
         "-> check is one index lookup.\n"
         "Grant: insert new rows.\n"
         "Revoke: delete and re-derive.\nCurrent state only."),
        ("rbac", 0.68, "Schema rbac",
         "Conventional RBAC0.\n"
         "roles, user_roles,\n"
         "role_permissions, permissions.\n"
         "One role per group; nested groups\n"
         "and folder inheritance are\nflattened into assignments."),
    ]
    for key, x, schema, body in cols:
        c = COLORS[key]
        box(ax, x, 0.40, 0.29, 0.33, "", fc="white", ec=c, lw=2)
        ax.add_patch(FancyBboxPatch((x, 0.67), 0.29, 0.06, boxstyle="round,pad=0.0,rounding_size=0.03",
                                    fc=c, ec=c))
        ax.text(x + 0.145, 0.70, LABELS[key], ha="center", va="center", color="white",
                weight="bold", size=11)
        ax.text(x + 0.145, 0.65, schema, ha="center", va="center", color=MUTED, size=8.5,
                family="monospace")
        ax.text(x + 0.145, 0.515, body, ha="center", va="center", size=9.3, linespacing=1.4)
        arrow(ax, (x + 0.145, 0.79), (x + 0.145, 0.735))

    # Bottom: the shared, authoritative store.
    box(ax, 0.03, 0.06, 0.94, 0.20, "", fc="#eef2f7", ec="#5a6b80", lw=1.5)
    ax.text(0.5, 0.23, "Shared source of truth (schema public)", ha="center", va="center",
            weight="bold", size=11)
    ax.text(0.05, 0.135,
            "entities registry\n"
            "  BIGINT ids from one global sequence;\n"
            "  users / groups / objects attach via\n"
            "  composite foreign keys",
            ha="left", va="center", size=9, linespacing=1.4)
    ax.text(0.37, 0.135,
            "relationship_tuples\n"
            "  object#relation @ subject[#relation]\n"
            "  valid_from / valid_to: revoking sets\n"
            "  valid_to, rows are never deleted",
            ha="left", va="center", size=9, linespacing=1.4)
    ax.text(0.70, 0.135,
            "namespace (rules as data)\n"
            "  this · computed_userset ·\n"
            "  tuple_to_userset (union only)\n"
            "  e.g. editor => viewer, parent's viewer",
            ha="left", va="center", size=9, linespacing=1.4)

    # Arrows between strategies and the store.
    arrow(ax, (0.175, 0.40), (0.175, 0.26), color=COLORS["rebac_cte"], lw=2, style="<|-|>")
    ax.text(0.185, 0.33, "reads and writes tuples;\ntraverses them on\nevery check",
            size=8.5, color=COLORS["rebac_cte"], va="center")
    for key, x in (("rebac_closure", 0.50), ("rbac", 0.825)):
        arrow(ax, (x, 0.40), (x, 0.26), color=COLORS[key], lw=2, style="<|-|>")
        ax.text(x + 0.01, 0.33, "writes tuple + updates its\nderived tables in the\nsame transaction",
                size=8.5, color=COLORS[key], va="center")

    # Oracle requirement.
    ax.text(0.5, 0.005,
            "Every strategy must agree 100% with an independent pure-Python BFS oracle "
            "before it is benchmarked.",
            ha="center", va="bottom", size=9, style="italic", color=MUTED)

    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- figure 2
def fig2_seed_check(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(12, 6.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    W, H = 0.12, 0.085
    nodes = {
        "doc101": (0.02, 0.62, "document:\nDocument 101", "#fbe9d6"),
        "doc102": (0.02, 0.24, "document:\nDocument 102", "#f2f2f2"),
        "alpha": (0.28, 0.62, "folder:\nProject Alpha", "#fbe9d6"),
        "beta": (0.28, 0.24, "folder:\nProject Beta", "#f2f2f2"),
        "eng": (0.555, 0.62, "group:\nengineering", "#fbe9d6"),
        "hr": (0.555, 0.24, "group:\nhr", "#f2f2f2"),
    }
    for _k, (x, y, t, fc) in nodes.items():
        box(ax, x, y, W, H, t, fc=fc, size=9.5)

    users = {"Gaurav": 0.78, "Rahul": 0.50, "Priya": 0.24}
    verdict = {"Gaurav": ("ALLOW", "#3a9a5b"), "Rahul": ("ALLOW", "#3a9a5b"),
               "Priya": ("DENY", "#c0392b")}
    UX = 0.84
    for u, y in users.items():
        box(ax, UX, y, 0.12, H, f"user:\n{u}", fc="white", size=9.5)

    def mid_r(k):
        x, y, *_ = nodes[k]
        return (x + W, y + H / 2)

    def mid_l(k):
        x, y, *_ = nodes[k]
        return (x, y + H / 2)

    def user_l(u, dy=0.0):
        return (UX, users[u] + H / 2 + dy)

    hot = "#c96a12"
    # Tuples (arrows). Labels sit below each arrow: the tuple, then the rewrite rule using it.
    def label_below(x, y, text, color):
        ax.text(x, y, text, ha="center", va="top", size=8.2, color=color, linespacing=1.3)

    arrow(ax, mid_r("doc101"), mid_l("alpha"), color=hot, lw=2.2)
    label_below(0.21, 0.595, "parent\n(tuple_to_userset:\nparent's viewer)", hot)
    arrow(ax, mid_r("doc102"), mid_l("beta"), color=MUTED)
    label_below(0.21, 0.215, "parent", MUTED)

    arrow(ax, mid_r("alpha"), mid_l("eng"), color=hot, lw=2.2)
    label_below(0.4775, 0.595, "viewer @\nengineering#member\n(this: userset subject)", hot)
    arrow(ax, mid_r("beta"), mid_l("hr"), color=MUTED)
    label_below(0.4775, 0.215, "viewer @\nhr#member", MUTED)

    # Alpha owner -> Gaurav, arcing above everything.
    ax_, ay_, *_ = nodes["alpha"]
    arrow(ax, (ax_ + W / 2, ay_ + H), user_l("Gaurav", 0.025), color=hot, lw=2.2, rad=-0.3)
    ax.text(0.60, 0.975, "owner @ Gaurav  (computed_userset: owner => editor => viewer)",
            ha="center", va="top", size=8.2, color=hot)

    arrow(ax, mid_r("eng"), user_l("Gaurav", -0.015), color=hot, lw=2.2)
    arrow(ax, mid_r("eng"), user_l("Rahul"), color=hot, lw=2.2)
    ax.text(0.79, 0.668, "member", ha="center", va="center", size=8.2, color=hot)
    arrow(ax, mid_r("hr"), user_l("Priya"), color=MUTED)
    label_below(0.76, 0.215, "member", MUTED)

    # Verdicts for check(user, viewer, document:101).
    ax.text(1.0, 0.90, "check(user, viewer,\nDocument 101)", ha="center", va="bottom",
            size=8.8, weight="bold")
    for u, y in users.items():
        v, c = verdict[u]
        ax.text(0.97, y + H / 2, v, ha="left", va="center", weight="bold", color=c, size=10)

    # Path list.
    ax.text(0.03, 0.12,
            "Paths that grant viewer on Document 101 (highlighted):\n"
            "  Gaurav: Doc 101 -parent-> Alpha -viewer-> engineering#member -> Gaurav      (depth 3)\n"
            "  Gaurav: Doc 101 -parent-> Alpha -owner-> Gaurav   (owner implies viewer)     (depth 2)\n"
            "  Rahul:  Doc 101 -parent-> Alpha -viewer-> engineering#member -> Rahul       (depth 3)\n"
            "  Priya:  only reachable from Project Beta, which is not Document 101's parent  -> no path",
            ha="left", va="top", size=8.6, family="monospace", linespacing=1.45)

    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- figure 3
SHAPES = ("shallow_wide", "deep_narrow", "diamond_heavy", "cyclic")
STRATS = ("rebac_cte", "rebac_closure", "rbac")


def load_checks(shape: str):
    """{(strategy, depth_or_'deny', rep): [latency_ms, ...]} for ok check rows."""
    out: dict[tuple[str, object, int], list[float]] = defaultdict(list)
    with gzip.open(RAW / f"{SCALE}_{shape}" / "reads.csv.gz", "rt", newline="") as f:
        for r in csv.DictReader(f):
            if r["op"] != "check" or r["status"] != "ok":
                continue
            d: object = int(r["depth"]) if r["expected"] == "True" else "deny"
            out[(r["strategy"], d, int(r["rep"]))].append(int(r["latency_ns"]) / 1e6)
    return out


def fig3_check_latency(path: Path) -> list[str]:
    fig, axes = plt.subplots(1, 4, figsize=(14, 4.4), sharey=True)
    notes: list[str] = []
    for ax, shape in zip(axes, SHAPES):
        data = load_checks(shape)
        depths = sorted({d for (_s, d, _r) in data if d != "deny"})
        xs_all = list(range(len(depths))) + [len(depths) + 0.6]
        for s in STRATS:
            meds, lo, hi = [], [], []
            for d in depths + ["deny"]:
                per_rep = [statistics.median(data[(s, d, r)]) for r in range(3) if data.get((s, d, r))]
                pooled = [v for r in range(3) for v in data.get((s, d, r), [])]
                meds.append(statistics.median(pooled))
                lo.append(min(per_rep))
                hi.append(max(per_rep))
                notes.append(f"{shape},{s},{d},n={len(pooled)},median_ms={statistics.median(pooled):.3f}")
            c = COLORS[s]
            n = len(depths)
            ax.plot(xs_all[:n], meds[:n], "-o", color=c, ms=3.5, lw=1.6, label=LABELS[s])
            ax.fill_between(xs_all[:n], lo[:n], hi[:n], color=c, alpha=0.18, lw=0)
            ax.errorbar([xs_all[n]], [meds[n]], yerr=[[meds[n] - lo[n]], [hi[n] - meds[n]]],
                        fmt="D", color=c, ms=5, capsize=3)
        ax.set_yscale("log")
        ticks = list(range(len(depths))) + [len(depths) + 0.6]
        labels = [str(d) if (i % 2 == 0 or len(depths) <= 8) else "" for i, d in enumerate(depths)] + ["deny"]
        ax.set_xticks(ticks, labels, fontsize=8.5)
        ax.set_title(shape.replace("_", "-"), fontsize=10.5)
        ax.set_xlabel("path depth of ALLOW checks")
        ax.grid(axis="y", which="major", color="#dddddd", lw=0.7)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("median check latency (ms, log scale)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.06))
    fig.text(0.5, -0.04,
             f"Phase 7, scale {SCALE}, 5,000 checks x 3 repetitions per strategy and shape. "
             f"Source: results/raw/{SCALE}_<shape>/reads.csv.gz",
             ha="center", size=8.5, color=MUTED, style="italic")
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return notes


def main() -> None:
    """Usage: python scripts/make_report_figures.py [--results-dir <results-directory>]  (default results/;
    --results is an alias)"""
    global RAW
    import sys
    for opt in ("--results-dir", "--results"):
        if opt in sys.argv:
            RAW = Path(sys.argv[sys.argv.index(opt) + 1]).resolve() / "raw"
    OUT.mkdir(parents=True, exist_ok=True)
    fig1_architecture(OUT / "fig1_architecture.png")
    fig2_seed_check(OUT / "fig2_seed_check.png")
    notes = fig3_check_latency(OUT / "fig3_check_latency.png")
    (OUT / "fig3_check_latency_values.csv").write_text(
        "shape,strategy,depth,n,median_ms\n"
        + "\n".join(n.replace("n=", "").replace("median_ms=", "") for n in notes) + "\n",
        encoding="utf-8")
    print(f"wrote 3 figures to {OUT}")


if __name__ == "__main__":
    main()
