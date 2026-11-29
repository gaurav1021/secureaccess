"""Re-run harness additions: --results-dir (every output under the chosen directory) and the power
watchdog (a switch to battery abandons the configuration; --resume re-runs it from the start).

The two integration tests run the harness against secureaccess_bench with a tiny profile and a
fake power probe; they write only to pytest's temporary directory and check that results/ is not
touched.
"""

from __future__ import annotations

import csv
import hashlib
import json
import threading
import time
from dataclasses import replace
from pathlib import Path

import pytest

from secureaccess import analysis, benchmark
from secureaccess.db import REPO_ROOT
from secureaccess.runcontrol import CapExceeded, Guard, PowerLost, PowerWatchdog


# --- unit tests (no database) --------------------------------------------------------------

class _FakeGuard:
    def __init__(self) -> None:
        self.power_lost = False
        self.tripped: list[str] = []

    def trip_power(self, reason: str) -> None:
        self.power_lost = True
        self.tripped.append(reason)


def _probe(states: list[bool]):      # type: ignore[no-untyped-def]
    it = iter(states)
    last = {"v": True}

    def probe() -> dict:
        last["v"] = next(it, last["v"])
        return {"on_ac": last["v"], "battery_percent": 100 if last["v"] else 99, "power_scheme": "Balanced"}
    return probe


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_watchdog_logs_changes_and_trips_the_running_configuration(tmp_path: Path) -> None:
    log = tmp_path / "power_log.csv"
    wd = PowerWatchdog(_probe([True, True, True, False, False, True]), log, poll_s=3600)
    guard = _FakeGuard()
    wd.current_guard, wd.current_config = guard, "S_cyclic"      # type: ignore[assignment]
    assert [wd.poll() for _ in range(6)] == [True, True, True, False, False, True]
    assert guard.tripped == ["switched to battery (99 %)"]        # tripped once, not on every poll
    assert [r["event"] for r in _rows(log)] == ["start", "change", "change"]
    assert [r["on_ac"] for r in _rows(log)] == ["True", "False", "True"]
    assert _rows(log)[1]["config"] == "S_cyclic"


def test_watchdog_in_allow_battery_mode_only_logs(tmp_path: Path) -> None:
    wd = PowerWatchdog(_probe([True, False]), tmp_path / "p.csv", poll_s=3600, enforce=False)
    guard = _FakeGuard()
    wd.current_guard = guard                                        # type: ignore[assignment]
    wd.poll(); wd.poll()
    assert guard.tripped == [] and wd.on_battery
    wd.check()                                                      # does not raise
    assert len(_rows(tmp_path / "p.csv")) == 2


def test_watchdog_check_and_guard_raise_power_lost_not_cap_exceeded(tmp_path: Path) -> None:
    wd = PowerWatchdog(_probe([False]), tmp_path / "p.csv", poll_s=3600)
    wd.poll()
    with pytest.raises(PowerLost):
        wd.check()
    g = Guard(None, None)
    g.power_lost, g.reason = True, "switched to battery"
    with pytest.raises(PowerLost):
        g.check()
    g2 = Guard(None, None)
    g2.reason = "time cap 10 s exceeded"
    with pytest.raises(CapExceeded):
        g2.check()
    assert not issubclass(PowerLost, CapExceeded)                   # never recorded as infeasible


def test_log_parser_reads_full_dates_and_keeps_the_last_attempt(tmp_path: Path) -> None:
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "run_M.log").write_text("\n".join([
        "[2026-11-29 10:00:00] RUN start: profile full",
        "[2026-11-29 10:00:01] M_cyclic: generate",
        "[2026-11-29 10:00:02] M_cyclic: load (9684 tuples)",
        "[2026-11-29 10:05:00] M_cyclic: POWER LOST in reads: switched to battery; configuration abandoned",
        "[2026-11-29 11:00:00] RUN start: profile full, resume True",
        "[2026-11-29 11:00:01] M_cyclic: generate",
        "[2026-11-29 11:00:02] M_cyclic: load (9684 tuples)",
        "[2026-11-29 23:59:59] M_cyclic: reads",
        "[2026-11-30 00:30:00] M_cyclic: completed",
    ]) + "\n", encoding="utf-8")
    ev = analysis._parse_logs(tmp_path)
    assert list(ev.event) == ["generate", "load", "reads", "completed"]
    assert str(ev.time.min()) == "2026-11-29 11:00:01" and str(ev.time.max()) == "2026-11-30 00:30:00"


def test_analysis_main_accepts_results_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[Path] = []
    monkeypatch.setattr(analysis, "analyze", lambda p: seen.append(p) or [])
    assert analysis.main(["x", "--results-dir", str(tmp_path)]) == 0
    assert analysis.main(["x", str(tmp_path)]) == 0
    assert analysis.main(["x"]) == 0
    assert seen == [tmp_path, tmp_path, Path("results")]


# --- integration: the harness against secureaccess_bench -----------------------------------

TINY = replace(benchmark.PROFILES["smoke"], checks=200, warmup=20, lookups=5, expands=5, writes_per_type=2,
               mixed_ops=44, ratios=(10, 1), consistency_seconds=0.3)


def _fingerprint(root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.fixture
def tiny_profile(monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setitem(benchmark.PROFILES, "tiny", TINY)
    return "tiny"


def test_every_output_goes_under_the_results_dir(tmp_path: Path, tiny_profile: str) -> None:
    before = _fingerprint(REPO_ROOT / "results")
    out = tmp_path / "rerun"
    benchmark.run(out, tiny_profile, ["S"], ["shallow_wide"], list(benchmark.STRATEGIES),
                  power_probe=_probe([True]), power_poll_s=0.2)
    raw = out / "raw" / "S_shallow_wide"
    for name in ("load.csv", "storage.csv", "reads.csv.gz", "writes.csv.gz", "mixed.csv.gz",
                 "consistency.csv.gz", "verify.csv", "workload_checks.csv.gz"):
        assert (raw / name).exists(), name
    assert any((out / "plans" / "S_shallow_wide").glob("*.txt"))
    log = (out / "logs" / "run_S.log").read_text(encoding="utf-8")
    assert "S_shallow_wide: generate" in log and "S_shallow_wide: completed" in log and "RUN finished" in log
    env = json.loads((out / "env.json").read_text(encoding="utf-8"))
    assert env["run"]["scales"] == ["S"] and "finished_at" in env
    assert [r["event"] for r in _rows(out / "power_log.csv")] == ["start", "stop"]
    assert _rows(out / "power_events.csv") is not None                          # written (may be empty)
    assert json.loads((out / "progress.json").read_text())["configs"]["S_shallow_wide"]["status"] == "completed"
    assert _fingerprint(REPO_ROOT / "results") == before                          # results/ untouched


def test_switch_to_battery_abandons_the_configuration_and_resume_reruns_it(tmp_path: Path,
                                                                           tiny_profile: str) -> None:
    before = _fingerprint(REPO_ROOT / "results")
    out = tmp_path / "rerun"
    started = time.monotonic()
    battery = threading.Event()
    running_since: list[float] = []

    def probe() -> dict:
        # switch to battery 1 s after the configuration started (its guard is set while it runs)
        if benchmark.GUARD is not None and not running_since:
            running_since.append(time.monotonic())
        if running_since and time.monotonic() - running_since[0] > 1.0 and not resumed.is_set():
            battery.set()
        on_ac = not battery.is_set()
        return {"on_ac": on_ac, "battery_percent": 100 if on_ac else 99, "power_scheme": "Balanced"}

    resumed = threading.Event()

    with pytest.raises(SystemExit) as exc:
        benchmark.run(out, tiny_profile, ["S"], ["shallow_wide"], list(benchmark.STRATEGIES),
                      power_probe=probe, power_poll_s=0.2)
    assert exc.value.code == benchmark.POWER_LOST_EXIT
    assert time.monotonic() - started < 60
    progress = json.loads((out / "progress.json").read_text())
    assert "S_shallow_wide" not in progress["configs"]                           # not finished
    assert not (out / "raw" / "S_shallow_wide" / "infeasible.csv").exists()     # not infeasible
    assert [r["event"] for r in _rows(out / "power_log.csv")][:2] == ["start", "change"]
    env = json.loads((out / "env.json").read_text(encoding="utf-8"))
    assert "power_lost" in env
    log = (out / "logs" / "run_S.log").read_text(encoding="utf-8")
    assert "POWER LOST" in log and "RUN stopped" in log

    with pytest.raises(SystemExit):                                              # still on battery: refuses
        benchmark.run(out, tiny_profile, ["S"], ["shallow_wide"], list(benchmark.STRATEGIES), resume=True,
                      power_probe=probe, power_poll_s=0.2)
    resumed.set()
    battery.clear()
    benchmark.run(out, tiny_profile, ["S"], ["shallow_wide"], list(benchmark.STRATEGIES), resume=True,
                  power_probe=probe, power_poll_s=0.2)
    progress = json.loads((out / "progress.json").read_text())
    assert progress["configs"]["S_shallow_wide"]["status"] == "completed"
    log = (out / "logs" / "run_S.log").read_text(encoding="utf-8")
    assert log.count("S_shallow_wide: generate") == 2                            # re-run from the start
    assert (out / "raw" / "S_shallow_wide" / "verify.csv").exists()
    ev = analysis._parse_logs(out)
    assert list(ev.event).count("generate") == 1                                 # last attempt only
    assert _fingerprint(REPO_ROOT / "results") == before
