r"""Build a combined results directory from the Phase 7 run and the re-run of some configurations.

Purpose
    results/combined/ = the re-run configurations (from results/rerun/) + every other configuration
    copied unchanged from results/. Nothing under the source directories is modified.
      raw/<tag>/, plans/<tag>/      copied unchanged from the configuration's source
      env.json                      the Phase 7 env.json (profile, machine, settings); the re-run's
                                    env.json is kept as env_rerun.json
      logs/run_phase7_<x>.log, logs/run_rerun_<x>.log    both runs' harness logs
      power_events.csv              Windows power events: the Phase 7 file, the events between the two
                                    runs and during the re-run (read from the Windows event log)
      power_log_rerun.csv           the re-run's power watchdog log
      investigation/                the Strategy A phase-gap investigation (if present)
      manifest.json                 where each configuration came from, which harness produced it,
                                    and reclassify_over_limit_writes = true (secureaccess.analysis
                                    then counts completed writes over the statement timeout as
                                    timeouts in every configuration alike)

Usage
    .\.venv\Scripts\python.exe scripts\combine_results.py --base results --rerun results\rerun `
        --out results\combined --configs M_cyclic XL_cyclic XL_diamond_heavy
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

from secureaccess import benchmark
from secureaccess.db import REPO_ROOT

EVENT_FIELDS = ["local_time", "utc_time", "ac_online", "remaining_capacity_mwh", "full_charge_capacity_mwh"]


def invocations(env: dict) -> list[dict]:
    """Every harness invocation recorded in an env.json, oldest first."""
    runs = [env] + list(env.get("resumed", []))
    return sorted(runs, key=lambda r: r["started_at"])


def invocation_for(env: dict, finished_at: str) -> dict:
    """The invocation that finished a configuration: the latest one started before it finished."""
    started = [r for r in invocations(env) if r["started_at"] <= finished_at]
    return started[-1] if started else invocations(env)[0]


def read_events(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:
        return [{k: r[k] for k in EVENT_FIELDS} for r in csv.DictReader(f)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", type=Path, default=Path("results"))
    ap.add_argument("--rerun", type=Path, default=Path("results/rerun"))
    ap.add_argument("--out", type=Path, default=Path("results/combined"))
    ap.add_argument("--configs", nargs="+", required=True, help="configurations taken from --rerun")
    args = ap.parse_args()
    base, rerun, out = (p.resolve() for p in (args.base, args.rerun, args.out))
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty")
    for src in (base, rerun):
        if out == src or src.is_relative_to(out):
            raise SystemExit("--out must be a new directory, not a source")
    base_env = json.loads((base / "env.json").read_text(encoding="utf-8"))
    rerun_env = json.loads((rerun / "env.json").read_text(encoding="utf-8"))
    base_prog = json.loads((base / "progress.json").read_text(encoding="utf-8"))["configs"]
    rerun_prog = json.loads((rerun / "progress.json").read_text(encoding="utf-8"))["configs"]
    missing = [c for c in args.configs if rerun_prog.get(c, {}).get("status") not in ("completed", "infeasible")]
    if missing:
        raise SystemExit(f"not finished in {rerun}: {missing}")

    out.mkdir(parents=True, exist_ok=True)
    manifest: dict = {
        "created_at": datetime.now(UTC).isoformat(),
        "base": base.relative_to(REPO_ROOT).as_posix(), "rerun": rerun.relative_to(REPO_ROOT).as_posix(),
        "reclassify_over_limit_writes": True,
        "notes": {
            "reclassification": "secureaccess.analysis counts a completed write whose client-side time exceeded "
                                "the statement timeout as a timeout, in every configuration (manifest flag).",
            "phase7_harness": "Phase 7 harness: after an undo retry, RESET statement_timeout removed the "
                              "session's timeout; no power watchdog (power recorded before/after each "
                              "configuration only).",
            "rerun_harness": "Fixed harness: undo retry restores the session's statement_timeout; power "
                             "watchdog every 30 s abandons a configuration on battery (--resume re-runs it).",
        },
        "configurations": {},
    }
    for tag in sorted(set(base_prog) | set(args.configs)):
        from_rerun = tag in args.configs
        src, env, prog = (rerun, rerun_env, rerun_prog) if from_rerun else (base, base_env, base_prog)
        for sub in ("raw", "plans"):
            if (src / sub / tag).exists():
                shutil.copytree(src / sub / tag, out / sub / tag)
        inv = invocation_for(env, prog[tag]["finished_at"])
        manifest["configurations"][tag] = {
            "source": src.relative_to(REPO_ROOT).as_posix(),
            "run": "rerun" if from_rerun else "phase7",
            "status": prog[tag]["status"],
            "finished_at_utc": prog[tag]["finished_at"],
            "harness_commit": inv["git"]["commit"][:7],
            "harness_dirty": inv["git"]["dirty"],
            "harness": "fixed (RESET fix, power watchdog)" if from_rerun else "phase7 (RESET bug, no watchdog)",
        }

    shutil.copy2(base / "env.json", out / "env.json")
    shutil.copy2(rerun / "env.json", out / "env_rerun.json")
    (out / "logs").mkdir()
    for log in sorted((base / "logs").glob("run_*.log")):
        shutil.copy2(log, out / "logs" / log.name.replace("run_", "run_phase7_", 1))
    for log in sorted((rerun / "logs").glob("run_*.log")):
        shutil.copy2(log, out / "logs" / log.name.replace("run_", "run_rerun_", 1))
    if (rerun / "power_log.csv").exists():
        shutil.copy2(rerun / "power_log.csv", out / "power_log_rerun.csv")
    if (rerun / "investigation").exists():
        shutil.copytree(rerun / "investigation", out / "investigation")

    # Power events: the Phase 7 file, then every event since its last one (Windows event log, which
    # also covers the re-run), then the re-run's own file; duplicates (same utc_time) dropped.
    events = read_events(base / "power_events.csv")
    last = datetime.strptime(events[-1]["local_time"], "%Y-%m-%d %H:%M:%S") if events else datetime(2000, 1, 1)
    tmp = out / "_events"
    tmp.mkdir()
    benchmark.export_power_events(tmp, last)
    later = read_events(tmp / "power_events.csv")
    shutil.rmtree(tmp)
    seen = {e["utc_time"] for e in events}
    for e in later + read_events(rerun / "power_events.csv"):
        if e["utc_time"] not in seen:
            events.append(e)
            seen.add(e["utc_time"])
    events.sort(key=lambda e: e["utc_time"])
    with (out / "power_events.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, EVENT_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(events)
    manifest["power_events"] = {"phase7_file_rows": len(read_events(base / "power_events.csv")),
                                "rows": len(events), "added_from_windows_event_log_after": last.isoformat()}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}: {len(manifest['configurations'])} configurations "
          f"({len(args.configs)} from {manifest['rerun']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
