"""Phase 7 run control (secureaccess/runcontrol.py and its use in benchmark.py), without a database:
timeout budgets, the cap guard's raise/clear behaviour, progress persistence, and run() refusing
to overwrite a run that has progress unless resuming.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from secureaccess import benchmark
from secureaccess.benchmark import Outcome, _budgeted
from secureaccess.runcontrol import CapExceeded, Guard, Progress, TimeoutBudget


def test_timeout_budget_skips_after_limit() -> None:
    cfg = SimpleNamespace(guard=Guard(None, None), budget=TimeoutBudget(limit=2))
    calls = []

    def op() -> Outcome:
        calls.append(1)
        return Outcome(30_000_000_000, "timeout", error="canceling statement due to statement timeout")

    statuses = [_budgeted(cfg, ("reads", "rebac_cte", "lookup"), op).status for _ in range(5)]   # type: ignore[arg-type]
    assert statuses == ["timeout", "timeout", "skipped_after_timeouts", "skipped_after_timeouts",
                        "skipped_after_timeouts"]
    assert len(calls) == 2                                          # skipped operations never run
    other = _budgeted(cfg, ("reads", "rbac", "lookup"), lambda: Outcome(1, "ok"))   # type: ignore[arg-type]
    assert other.status == "ok"                                     # budgets are per (phase, strategy, op)
    assert not TimeoutBudget(limit=None).exhausted(("x",))


def test_guard_raises_after_a_cap_and_clears_only_disk() -> None:
    guard = Guard(time_cap_s=None, disk_cap_bytes=None)
    guard.check()                                                   # no cap: nothing raised
    guard.reason = "disk cap 1 GB exceeded"
    with pytest.raises(CapExceeded, match="disk"):
        guard.check()
    guard.clear_disk()
    guard.check()
    guard.reason = "time cap 60 s exceeded"
    guard.clear_disk()
    with pytest.raises(CapExceeded, match="time"):
        guard.check()


def test_progress_persists_and_reloads(tmp_path: Path) -> None:
    p = Progress(tmp_path)
    p.start_segment({"resume": False})
    p.mark("S_cyclic", "completed")
    p.mark("L_cyclic", "infeasible", "time cap")
    again = Progress(tmp_path)
    assert again.finished("S_cyclic") and again.finished("L_cyclic") and not again.finished("M_cyclic")
    assert again.configs["L_cyclic"]["status"] == "infeasible"
    assert len(again.data["segments"]) == 1                        # type: ignore[arg-type]


def test_run_refuses_to_overwrite_without_resume(tmp_path: Path) -> None:
    Progress(tmp_path).mark("S_cyclic", "completed")
    with pytest.raises(SystemExit, match="--resume"):
        benchmark.run(tmp_path, "smoke", ["S"], ["cyclic"], list(benchmark.STRATEGIES))


def test_profile_scale_overrides() -> None:
    from dataclasses import replace
    prof = replace(benchmark.PROFILES["full"], scale_overrides={"XL": {"checks": 2000, "reps": 2}})
    assert prof.for_scale("XL").checks == 2000 and prof.for_scale("XL").reps == 2
    assert prof.for_scale("L").checks == 5000
