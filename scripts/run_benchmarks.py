r"""Run the benchmark harness (CLAUDE.md 6) against secureaccess_bench.

Usage (PowerShell, from the repository root):
    .\.venv\Scripts\python.exe scripts\run_benchmarks.py --profile full --scales S M --results-dir results
    .\.venv\Scripts\python.exe scripts\run_benchmarks.py --profile smoke --scales S --results-dir results\smoke --allow-battery

Every configuration RELOADS secureaccess_bench (all data tables are emptied first).
Refuses to start on battery power unless --allow-battery is given (the power state is
recorded either way), or while a PostgreSQL setting waits for a restart. After a crash,
re-run the same command with --resume: finished configurations are skipped. A power watchdog stops
the run (exit code 75) if the machine switches to battery; --resume then re-runs the interrupted
configuration from the start. Every output goes under --results-dir (default results/; --out is an
alias). See secureaccess/benchmark.py for phases and output layout.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from secureaccess.benchmark import PROFILES, STRATEGIES, run
from secureaccess.generator import SCALES, SHAPES


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", choices=sorted(PROFILES), default="full")
    parser.add_argument("--scales", nargs="+", choices=list(SCALES), default=["S"])
    parser.add_argument("--shapes", nargs="+", choices=list(SHAPES), default=list(SHAPES))
    parser.add_argument("--strategies", nargs="+", choices=list(STRATEGIES), default=list(STRATEGIES))
    parser.add_argument("--results-dir", "--out", dest="results_dir", type=Path, default=Path("results"),
                        help="directory for every output: raw/, plans/, logs/, env.json, power logs (default results/)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--allow-battery", action="store_true")
    parser.add_argument("--resume", action="store_true",
                        help="continue a run in --results-dir: skip configurations finished in progress.json")
    args = parser.parse_args()
    run(args.results_dir, args.profile, args.scales, args.shapes, args.strategies, args.seed, args.allow_battery,
        args.resume)
    return 0


if __name__ == "__main__":
    sys.exit(main())
