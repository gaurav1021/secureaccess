"""Benchmark harness (CLAUDE.md 6). Writes raw per-operation CSVs; computes no statistics.

Purpose: for every (scale, shape) configuration, on the benchmark database only:
  1. load      generate the graph, COPY it into secureaccess_bench, build Strategy
               B's closure and Strategy C's RBAC tables (rebuild()), VACUUM ANALYZE;
               record times, row counts, storage per table and the expressiveness metric.
  2. reads     per repetition: one warmed-up connection per strategy; the check workload
               (50 % allow / 50 % deny across path depths), lookups and expands run in
               blocks of READ_BLOCK operations that cycle through the strategies (order
               rotated per block). Every check is compared with the oracle's answer.
  3. writes    per repetition, per strategy: write pairs (do + undo) of every type;
               latency and rows touched (tuples and derived rows).
  4. mixed     read:write ratios (default 1000:1, 100:1, 10:1, 1:1); write slots
               alternate the do and undo of a pair, so reads run against the changed state.
               Every check is compared with the oracle's answer for the state it ran on
               (the loaded state, or the loaded state plus the pending "do").
  5. consistency  a reader checks a probe permission in a loop under READ COMMITTED or
               REPEATABLE READ while a writer revokes it; every check is recorded.
  6. plans     EXPLAIN (ANALYZE, BUFFERS) of representative operations, captured with
               session-level auto_explain (nested statements inside the functions). Runs
               after every timed phase; timed sessions assert auto_explain is off.
  7. verify    Strategy B and C state equals a full recomputation (diff() empty).

Method: autocommit (one transaction per operation), prepared statements
(prepare_threshold 0), client-side timing with time.perf_counter_ns(),
statement_timeout per operation. Timeouts, depth-limit errors and other errors are
recorded as results, never discarded. The harness refuses to start on battery power
or while a server setting waits for a restart; env.json records the settings.

Output layout (under the results directory, --results-dir, default results/):
  env.json                     machine, PostgreSQL settings, driver, git commit, profile
  logs/run_<scales>.log        the harness's console output (appended on --resume)
  power_log.csv                the power watchdog's readings: start, every change, stop
  power_events.csv             Windows power-source changes (Kernel-Power event 105) during the run
  progress.json                finished configurations (for --resume)
  raw/<scale>_<shape>/load.csv, storage.csv, expressiveness.csv, verify.csv (plain CSV) and
                     workload_checks, reads, writes, mixed, consistency (.csv.gz, gzip-compressed CSV)
  plans/<scale>_<shape>/<strategy>_<operation>.txt

Known limitations:
- Single client connection per measurement (no concurrency other than the
  consistency experiment).
- Write pairs restore the current state, but each revoke-and-re-grant leaves a
  revoked history row; history grows by at most one row per such pair.
- Lookup and expand results are recorded as result sizes; only checks are
  compared with the oracle during the run (reads and mixed phases; the
  consistency experiment records the observed answers, which are its result).
- A derived-state build cancelled by its cap is rolled back; the rows it had
  inserted are counted from pg_stat_all_tables.n_tup_ins, which includes rows of
  aborted transactions.
- The consistency experiment adds one probe user to the benchmark database.
- Power: a PowerWatchdog (runcontrol) polls the power source every 30 s. On battery the running
  configuration is cancelled and left unfinished, the run exits with code 75
  (POWER_LOST_EXIT), and --resume re-runs that configuration from the start. Up to one poll
  interval can run on battery before the cancellation.
"""

from __future__ import annotations

import csv
import gzip
import json
import platform
import random
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path

import psycopg

from secureaccess import driver
from secureaccess.adapters import ClosureAdapter, CteAdapter, DepthLimitExceeded, MutationResult, RbacAdapter
from secureaccess.db import REPO_ROOT, connect
from secureaccess.generator import SHAPES, Graph, config_seed, generate, load_graph, reset_bench
from secureaccess.oracle import Oracle, RelationTuple
from secureaccess.oracle_loader import load_namespace
from secureaccess.runcontrol import CapExceeded, Guard, PowerLost, PowerWatchdog, Progress, TimeoutBudget
from secureaccess.workload import (CheckOp, WriteOp, build_checks, build_expands, build_lookups,
                                   build_writes, oracle_after, pending_label)

STRATEGIES: dict[str, type] = {"rebac_cte": CteAdapter, "rebac_closure": ClosureAdapter, "rbac": RbacAdapter}
DERIVED = {"rebac_closure", "rbac"}          # strategies with derived state built at load


@dataclass(frozen=True)
class Profile:
    checks: int
    warmup: int
    reps: int
    lookups: int
    expands: int
    writes_per_type: int
    mixed_ops: int
    ratios: tuple[int, ...] = (1000, 100, 10, 1)
    consistency_seconds: float = 1.0
    statement_timeout_s: int = 30
    build_timeout_s: int = 3600
    verify: bool = True
    # Phase 7 caps (None = no cap). A configuration over its time or disk cap is recorded as
    # infeasible (runcontrol.Guard); a strategy whose build exceeds build_time_cap_s or the disk
    # cap is recorded as infeasible for that configuration while the others continue.
    config_time_cap_s: int | None = None
    build_time_cap_s: int | None = None
    disk_cap_gb: float | None = None
    timeout_skip_after: int | None = 20          # per (phase, strategy, operation): see TimeoutBudget
    # diff() recomputes a strategy's whole derived state (about the cost of a rebuild); skip it
    # (recorded) for a strategy whose build took longer than this. None = always verify.
    verify_max_build_s: int | None = None
    # Per (shape, strategy) build cap replacing build_time_cap_s, as {"cyclic:rebac_closure": 1800}.
    # Used for builds that planning probes projected far above build_time_cap_s; the attempt is
    # measured and recorded (rows built, rate, elapsed), the projection is not.
    build_cap_overrides: dict = field(default_factory=dict)
    scale_overrides: dict = field(default_factory=dict)   # {"XL": {"checks": 2000, ...}}

    def build_cap_s(self, shape: str, strategy: str) -> int | None:
        return self.build_cap_overrides.get(f"{shape}:{strategy}", self.build_time_cap_s)

    def for_scale(self, scale: str) -> "Profile":
        return replace(self, **self.scale_overrides.get(scale, {}))


PROFILES: dict[str, Profile] = {
    # Section 6 methodology, with the Phase 7 caps approved by the user (PROGRESS.md, 2026-11-27).
    # build_timeout_s is the load/verify statement timeout, so it is at least the build cap.
    "full": Profile(checks=5000, warmup=500, reps=3, lookups=500, expands=500, writes_per_type=100, mixed_ops=2002,
                    config_time_cap_s=3600, build_time_cap_s=1800, disk_cap_gb=10, build_timeout_s=3600,
                    verify_max_build_s=1800,
                    scale_overrides={
                        "M": {"config_time_cap_s": 4 * 3600, "build_time_cap_s": 3600, "disk_cap_gb": 20},
                        "L": {"lookups": 100, "expands": 100, "config_time_cap_s": 10 * 3600,
                              "build_time_cap_s": 9000, "build_timeout_s": 9000, "disk_cap_gb": 40,
                              "build_cap_overrides": {"cyclic:rebac_closure": 1800}},
                        "XL": {"checks": 1000, "lookups": 50, "expands": 25, "writes_per_type": 25,
                               "mixed_ops": 1002, "config_time_cap_s": 8 * 3600, "build_time_cap_s": 9000,
                               "build_timeout_s": 9000, "disk_cap_gb": 60,
                               "build_cap_overrides": {"deep_narrow:rebac_closure": 1800,
                                                       "diamond_heavy:rebac_closure": 1800,
                                                       "cyclic:rebac_closure": 1800, "cyclic:rbac": 1800}},
                    }),
    # Same phases, small counts: for development of the harness itself.
    "smoke": Profile(checks=400, warmup=100, reps=1, lookups=40, expands=40, writes_per_type=5, mixed_ops=404,
                     consistency_seconds=0.5),
}


# --- environment -----------------------------------------------------------------------

def _ts() -> str:
    """Log-line timestamp (local time, with the date, so logs can be overlaid with power events)."""
    return f"{datetime.now():%Y-%m-%d %H:%M:%S}"


POWER_LOST_EXIT = 75          # exit code of a run stopped because the machine switched to battery


def export_power_events(out: Path, since: datetime) -> None:
    """Write the Windows power-source changes (System log, Kernel-Power event 105) since `since`
    (local time) to <out>/power_events.csv, in the format results/power_events.csv uses."""
    script = (
        f"$s = [datetime]'{since:%Y-%m-%d %H:%M:%S}';"
        "$e = Get-WinEvent -FilterHashtable @{LogName='System'; Id=105; StartTime=$s} -ErrorAction SilentlyContinue"
        " | Sort-Object TimeCreated;"
        "@($e | ForEach-Object { $x = [xml]$_.ToXml(); $d = @{};"
        " foreach ($n in $x.Event.EventData.Data) { $d[$n.Name] = $n.'#text' };"
        " [pscustomobject]@{ local_time = $_.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss');"
        " utc_time = $_.TimeCreated.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ');"
        " ac_online = $d['AcOnline']; remaining_capacity_mwh = $d['RemainingCapacity'];"
        " full_charge_capacity_mwh = $d['FullChargeCapacity'] } })")
    raw = subprocess.run(["powershell", "-NoProfile", "-Command", script + " | ConvertTo-Json -Compress"],
                         capture_output=True, text=True).stdout.strip()
    rows = json.loads(raw) if raw else []
    rows = [rows] if isinstance(rows, dict) else rows
    fields = ["local_time", "utc_time", "ac_online", "remaining_capacity_mwh", "full_charge_capacity_mwh"]
    with (out / "power_events.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: str(r.get(k, "")).lower() if k == "ac_online" else r.get(k, "") for k in fields})


class _Tee:
    """Copy everything written to stdout into a log file as well."""

    def __init__(self, stream: object, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.stream, self.file = stream, path.open("a", encoding="utf-8")

    def write(self, text: str) -> int:
        self.file.write(text)
        self.file.flush()
        return self.stream.write(text)      # type: ignore[attr-defined]

    def flush(self) -> None:
        self.file.flush()
        self.stream.flush()                 # type: ignore[attr-defined]

    def close(self) -> None:
        self.file.close()


def _powershell_json(script: str) -> dict:
    out = subprocess.run(["powershell", "-NoProfile", "-Command", script + " | ConvertTo-Json -Compress"],
                         capture_output=True, text=True).stdout
    return json.loads(out) if out.strip() else {}


def quick_power() -> dict:
    """Power source and battery level from kernel32.GetSystemPowerStatus: no process is started, so
    the power watchdog can poll it during measurements without adding load (power_snapshot runs
    PowerShell and is used only before and after configurations)."""
    import ctypes
    from ctypes import wintypes

    class SystemPowerStatus(ctypes.Structure):
        _fields_ = [("ACLineStatus", wintypes.BYTE), ("BatteryFlag", wintypes.BYTE),
                    ("BatteryLifePercent", wintypes.BYTE), ("SystemStatusFlag", wintypes.BYTE),
                    ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD)]

    st = SystemPowerStatus()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):      # type: ignore[attr-defined]
        return {"on_ac": True, "battery_percent": None, "power_scheme": None, "error": "GetSystemPowerStatus failed"}
    ac = st.ACLineStatus & 0xFF                     # 0 offline (battery), 1 online, 255 unknown
    pct = st.BatteryLifePercent & 0xFF              # 255 = unknown
    return {"on_ac": ac != 0, "battery_percent": None if pct == 255 else pct, "power_scheme": None}


def power_snapshot() -> dict:
    """Power source, power plan, CPU load and free commit memory (all of them distort long runs)."""
    return _powershell_json(
        "$os = Get-CimInstance Win32_OperatingSystem; $b = Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue;"
        "$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1;"
        "[pscustomobject]@{ on_ac = if ($b) { [bool]($b.BatteryStatus -eq 2) } else { $true };"
        r" power_scheme = ((powercfg /getactivescheme) -replace '^.*\(|\)$', '');"
        " cpu_load_percent = $cpu.LoadPercentage;"
        " battery_percent = if ($b) { $b.EstimatedChargeRemaining } else { $null };"
        " free_commit_gb = [math]::Round($os.FreeVirtualMemory/1MB, 2);"
        " free_ram_gb = [math]::Round($os.FreePhysicalMemory/1MB, 2) }")


def unapplied_settings(conn: psycopg.Connection) -> list[str]:
    """Configuration-file settings the server has not applied (e.g. waiting for a restart).
    pg_settings.pending_restart alone missed an ALTER SYSTEM shared_buffers change."""
    rows = conn.execute("SELECT name, setting, error FROM pg_file_settings WHERE NOT applied AND error IS NOT NULL")
    file_rows = [f"{n} = {v} ({e})" for n, v, e in rows.fetchall()]
    pending = [f"{n} (pending restart)" for (n,) in
               conn.execute("SELECT name FROM pg_settings WHERE pending_restart").fetchall()]
    return file_rows + pending


def capture_env(profile_name: str, profile: Profile, base_seed: int) -> dict:
    machine = _powershell_json(
        "$c = Get-CimInstance Win32_Processor | Select-Object -First 1; $s = Get-CimInstance Win32_ComputerSystem;"
        "$o = Get-CimInstance Win32_OperatingSystem;"
        "[pscustomobject]@{ cpu = $c.Name; cores = $c.NumberOfCores; logical_processors = $c.NumberOfLogicalProcessors;"
        " ram_gb = [math]::Round($s.TotalPhysicalMemory/1GB, 1); os = $o.Caption; os_version = $o.Version }")
    with connect("bench") as conn:
        settings = {name: {"value": value, "source": source, "sourcefile": sourcefile, "pending_restart": pending}
                    for name, value, source, sourcefile, pending in conn.execute(
            """SELECT name, setting || coalesce(' ' || unit, ''), source, sourcefile, pending_restart
                 FROM pg_settings
                WHERE name IN ('shared_buffers', 'work_mem', 'effective_cache_size', 'maintenance_work_mem',
                               'max_parallel_workers_per_gather', 'random_page_cost', 'jit', 'max_wal_size',
                               'synchronous_commit', 'hash_mem_multiplier', 'shared_preload_libraries',
                               'session_preload_libraries')""").fetchall()}
        version = conn.execute("SELECT version()").fetchone()[0]   # type: ignore[index]
        unapplied = unapplied_settings(conn)
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=REPO_ROOT, capture_output=True, text=True).stdout.strip())
    return {
        "started_at": datetime.now(UTC).isoformat(),
        "machine": machine,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "postgresql": {"version": version, "settings": settings, "unapplied_file_settings": unapplied},
        "driver": driver.active_implementation(),
        "git": {"commit": git, "dirty": dirty},
        "profile": {"name": profile_name, **asdict(profile)},
        "base_seed": base_seed,
        "power_at_start": power_snapshot(),
    }


# --- recording -----------------------------------------------------------------------

class CsvLog:
    """Append-only CSV with a fixed header. Paths ending in .gz are gzip-compressed (the
    per-operation files) and flushed every GZIP_FLUSH_ROWS rows; plain files after every row."""

    GZIP_FLUSH_ROWS = 1000

    def __init__(self, path: Path, header: list[str]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._gzip = path.suffix == ".gz"
        self._file = (gzip.open(path, "wt", newline="", encoding="utf-8") if self._gzip
                      else path.open("w", newline="", encoding="utf-8"))
        self._writer = csv.DictWriter(self._file, fieldnames=header, extrasaction="raise")
        self._writer.writeheader()
        self._rows = 0

    def row(self, **values: object) -> None:
        self._writer.writerow(values)
        self._rows += 1
        if not self._gzip or self._rows % self.GZIP_FLUSH_ROWS == 0:
            self._file.flush()

    def close(self) -> None:
        self._file.close()


GUARD: Guard | None = None          # the running configuration's cap guard (set by run_config)


@dataclass
class Outcome:
    latency_ns: int
    status: str                  # ok | depth_limit | timeout | error
    result: object = None
    error: str = ""


def timed(fn: Callable[..., object], *args: object) -> Outcome:
    """Call fn(*args) and time it client-side; errors become statuses."""
    t0 = time.perf_counter_ns()
    try:
        result = fn(*args)
        return Outcome(time.perf_counter_ns() - t0, "ok", result)
    except DepthLimitExceeded as exc:
        return Outcome(time.perf_counter_ns() - t0, "depth_limit", error=str(exc).splitlines()[0])
    except psycopg.errors.QueryCanceled as exc:
        status = "cap_exceeded" if GUARD is not None and GUARD.reason is not None else "timeout"
        return Outcome(time.perf_counter_ns() - t0, status, error=str(exc).splitlines()[0])
    except Exception as exc:  # recorded, not raised: one failing operation must not end the run
        return Outcome(time.perf_counter_ns() - t0, "error", error=f"{type(exc).__name__}: {str(exc).splitlines()[0] if str(exc) else ''}")


def assert_no_auto_explain(conn: psycopg.Connection) -> None:
    """Timed sessions must not run auto_explain (it adds work to every statement). It is loaded only
    in the plans phase's own session, which runs after all timed phases of a configuration."""
    row = conn.execute("SELECT current_setting('auto_explain.log_min_duration', true)").fetchone()
    if row is not None and row[0] not in (None, "-1"):
        raise RuntimeError(f"auto_explain is active in a timed session (log_min_duration = {row[0]})")


def timed_conn(statement_timeout_s: int, autocommit: bool = True) -> psycopg.Connection:
    """A benchmark-database connection for timed work: prepared statements from the first
    execution, a statement timeout, and auto_explain verified off."""
    conn = connect("bench", autocommit=autocommit)
    conn.prepare_threshold = 0                       # server-side prepared statements from the first execution
    conn.execute(f"SET statement_timeout = '{int(statement_timeout_s)}s'")
    assert_no_auto_explain(conn)
    if GUARD is not None:
        GUARD.register(conn)                         # cancelled by the guard when a cap is exceeded
    if not autocommit:
        conn.commit()
    return conn


@contextmanager
def bench_conn(statement_timeout_s: int, autocommit: bool = True) -> Iterator[psycopg.Connection]:
    conn = timed_conn(statement_timeout_s, autocommit)
    try:
        yield conn
    finally:
        conn.close()


def rotated(names: list[str], k: int) -> list[str]:
    k %= len(names)
    return names[k:] + names[:k]


def mutation_columns(result: object) -> dict[str, object]:
    if isinstance(result, MutationResult):
        return {"tuples_inserted": result.tuples_inserted, "tuples_revoked": result.tuples_revoked,
                "derived_inserted": result.derived_inserted, "derived_deleted": result.derived_deleted}
    return {"tuples_inserted": "", "tuples_revoked": "", "derived_inserted": "", "derived_deleted": ""}


# --- one configuration -------------------------------------------------------------------

@dataclass
class Config:
    scale: str
    shape: str
    profile: Profile
    strategies: list[str]
    raw: Path
    plans: Path
    base_seed: int
    guard: Guard
    budget: TimeoutBudget
    available: list[str] = field(default_factory=list)
    infeasible: list[dict[str, object]] = field(default_factory=list)
    build_seconds: dict[str, float] = field(default_factory=dict)

    @property
    def tag(self) -> dict[str, str]:
        return {"scale": self.scale, "shape": self.shape}

    def record_infeasible(self, scope: str, strategy: str, phase: str, reason: str, detail: str = "") -> None:
        self.infeasible.append(dict(scope=scope, strategy=strategy, phase=phase, reason=reason,
                                    elapsed_s=round(self.guard.elapsed_s(), 1),
                                    max_db_bytes=self.guard.max_db_bytes, detail=detail))
        log = CsvLog(self.raw / "infeasible.csv", ["scale", "shape", "scope", "strategy", "phase", "reason",
                                                   "elapsed_s", "max_db_bytes", "detail"])
        try:
            for row in self.infeasible:
                log.row(**self.tag, **row)
        finally:
            log.close()


DERIVED_TABLES = {"rebac_closure": ["rebac_closure.closure"],
                  "rbac": ["rbac.role_permissions", "rbac.user_roles", "rbac.permissions", "rbac.roles"]}


def insert_counts(conn: psycopg.Connection) -> dict[str, int]:
    """pg_stat n_tup_ins of the derived tables and this session's temp (scratch) tables.
    n_tup_ins also counts rows inserted by transactions that were later rolled back, so the
    difference across a cancelled build measures how far it got. The forced flush makes this
    backend's pending counters visible to the next statement."""
    conn.execute("SELECT pg_stat_force_next_flush()")
    rows = conn.execute(
        """
        -- derived tables of Strategies B and C, plus this session's scratch tables
        SELECT CASE WHEN c.relnamespace = pg_my_temp_schema() THEN 'pg_temp' ELSE s.schemaname::text END
               || '.' || s.relname::text, s.n_tup_ins::bigint
          FROM pg_stat_all_tables AS s JOIN pg_class AS c ON c.oid = s.relid
         WHERE s.schemaname IN ('rebac_closure', 'rbac') OR c.relnamespace = pg_my_temp_schema()""").fetchall()
    return {str(name): int(n) for name, n in rows}


def phase_load(cfg: Config, graph: Graph) -> None:
    log = CsvLog(cfg.raw / "load.csv", ["scale", "shape", "step", "seconds", "rows", "status", "detail"])
    try:
        log.row(**cfg.tag, step="power_before", seconds="", rows="", status="ok", detail=json.dumps(power_snapshot()))
        with bench_conn(cfg.profile.build_timeout_s) as conn:
            t0 = time.perf_counter()
            with conn.transaction():
                reset_bench(conn)
                load_graph(conn, graph)
            log.row(**cfg.tag, step="copy_load", seconds=round(time.perf_counter() - t0, 3),
                    rows=len(graph.tuples), status="ok",
                    detail=f"entities={len(graph.entity_rows())} seed={graph.seed}")
            cfg.guard.check()
            cfg.available = ["rebac_cte"] if "rebac_cte" in cfg.strategies else []
            for name in ("rebac_closure", "rbac"):
                if name not in cfg.strategies:
                    continue
                cap = cfg.profile.build_cap_s(cfg.shape, name)
                cap_kind = ("reduced cap (planning probe projected this build far above the standard cap)"
                            if f"{cfg.shape}:{name}" in cfg.profile.build_cap_overrides else "standard cap")
                limits = [v for v in (cap, cfg.profile.build_timeout_s, cfg.guard.remaining_s()) if v is not None]
                if name == "rbac":
                    conn.execute("SELECT rbac._scratch_reset()")   # scratch tables outlive a cancelled build
                before = insert_counts(conn)
                conn.execute(f"SET statement_timeout = '{int(min(limits))}s'")
                out = timed(STRATEGIES[name](conn).rebuild)
                if out.status == "ok":
                    log.row(**cfg.tag, step=f"build_{name}", seconds=round(out.latency_ns / 1e9, 3),
                            rows=out.result[1], status=out.status, detail="")   # type: ignore[index]
                    cfg.available.append(name)
                    cfg.build_seconds[name] = out.latency_ns / 1e9
                    continue
                # Infeasible for this strategy: measure how far the build got (its rows were
                # rolled back), free its space, continue with the others. A build cancelled
                # because the machine switched to battery is not infeasible: PowerLost.
                cfg.guard.check_power()
                conn.execute("SET statement_timeout = 0")
                after = insert_counts(conn)
                inserted = {k: after[k] - before.get(k, 0) for k in after if after[k] != before.get(k, 0)}
                derived_rows = sum(v for k, v in inserted.items() if k in DERIVED_TABLES[name])
                elapsed = out.latency_ns / 1e9
                progress_detail = json.dumps({
                    "elapsed_s": round(elapsed, 1), "cap_s": int(min(limits)), "cap_kind": cap_kind,
                    "rows_built": derived_rows, "rows_per_s": round(derived_rows / elapsed, 1) if elapsed else None,
                    "rows_inserted_by_table": inserted, "rolled_back": True, "error": out.error})
                log.row(**cfg.tag, step=f"build_{name}", seconds=round(elapsed, 3), rows=derived_rows,
                        status=out.status, detail=progress_detail)
                reason = cfg.guard.reason or (f"build exceeded {int(min(limits))} s" if out.status == "timeout"
                                              else out.status)
                cfg.record_infeasible("strategy", name, "build", reason, progress_detail)
                conn.execute(f"TRUNCATE {', '.join(DERIVED_TABLES[name])}")
                cfg.guard.clear_disk()
                cfg.guard.check()                     # a time cap ends the whole configuration
            conn.execute(f"SET statement_timeout = '{int(cfg.profile.build_timeout_s)}s'")
            t0 = time.perf_counter()
            for table in ("public.entities", "public.users", "public.groups", "public.objects",
                          "public.relationship_tuples", "rebac_closure.closure", "rbac.roles", "rbac.permissions",
                          "rbac.user_roles", "rbac.role_permissions"):
                conn.execute(f"VACUUM (ANALYZE) {table}")
            log.row(**cfg.tag, step="vacuum_analyze", seconds=round(time.perf_counter() - t0, 3), rows="",
                    status="ok", detail="")
            phase_storage(cfg, conn)
    finally:
        log.close()


def phase_storage(cfg: Config, conn: psycopg.Connection) -> None:
    log = CsvLog(cfg.raw / "storage.csv", ["scale", "shape", "table", "rows", "heap_bytes", "index_bytes", "total_bytes"])
    try:
        for name, rows, heap, index, total in conn.execute(
                """
                SELECT n.nspname || '.' || c.relname, c.reltuples::bigint,
                       pg_table_size(c.oid), pg_indexes_size(c.oid), pg_total_relation_size(c.oid)
                  FROM pg_class AS c JOIN pg_namespace AS n ON n.oid = c.relnamespace
                 WHERE c.relkind = 'r' AND n.nspname IN ('public', 'rebac_closure', 'rbac')
                 ORDER BY 1"""):
            log.row(**cfg.tag, table=name, rows=rows, heap_bytes=heap, index_bytes=index, total_bytes=total)
    finally:
        log.close()
    exp = CsvLog(cfg.raw / "expressiveness.csv", ["scale", "shape", "metric", "value"])
    try:
        counts = conn.execute("SELECT (SELECT count(*) FROM public.relationship_tuples WHERE valid_to IS NULL), "
                              "(SELECT count(*) FROM rebac_closure.closure)").fetchone()
        assert counts is not None
        exp.row(**cfg.tag, metric="active_tuples", value=counts[0])
        exp.row(**cfg.tag, metric="closure_rows", value=counts[1] if "rebac_closure" in cfg.available else "")
        if "rbac" in cfg.available:
            for key, value in asdict(RbacAdapter(conn).stats()).items():
                exp.row(**cfg.tag, metric=f"rbac_{key}", value=value)
    finally:
        exp.close()


def save_checks(cfg: Config, checks: list[CheckOp]) -> None:
    log = CsvLog(cfg.raw / "workload_checks.csv.gz",
                 ["scale", "shape", "seq", "user_id", "relation", "object_type", "object_id", "expected", "depth"])
    try:
        for i, c in enumerate(checks):
            log.row(**cfg.tag, seq=i, user_id=c.user_id, relation=c.relation, object_type=c.object_type,
                    object_id=c.object_id, expected=c.expected, depth="" if c.depth is None else c.depth)
    finally:
        log.close()


READ_BLOCK = 250   # operations per strategy before switching to the next one (reads phase)


def _blocks(n: int, size: int) -> list[range]:
    return [range(i, min(i + size, n)) for i in range(0, n, size)]


def phase_reads(cfg: Config, checks: list[CheckOp], lookups: list, expands: list) -> None:  # type: ignore[type-arg]
    """Per repetition: one connection per strategy, each warmed up; then the workloads run in
    blocks of READ_BLOCK operations, cycling through the strategies (order rotated per block),
    so slow drift of the machine (clock boost, core type, background load) affects every
    strategy alike instead of whichever ran last."""
    log = CsvLog(cfg.raw / "reads.csv.gz", ["scale", "shape", "strategy", "rep", "op", "block", "seq", "user_id",
                                         "relation", "object_type", "object_id", "expected", "depth", "result",
                                         "correct", "latency_ns", "status", "error"])
    p = cfg.profile

    def run_check(name: str, adapter: object, rep: int, block: int, i: int) -> None:
        c = checks[i]
        out = _budgeted(cfg, ("reads", name, "check"),
                        lambda: timed(adapter.check, c.user_id, c.relation, c.object_type, c.object_id))   # type: ignore[attr-defined]
        log.row(**cfg.tag, strategy=name, rep=rep, op="check", block=block, seq=i, user_id=c.user_id,
                relation=c.relation, object_type=c.object_type, object_id=c.object_id,
                expected=c.expected, depth="" if c.depth is None else c.depth,
                result="" if out.status != "ok" else out.result,
                correct="" if out.status != "ok" else out.result == c.expected,
                latency_ns=out.latency_ns, status=out.status, error=out.error)

    def run_lookup(name: str, adapter: object, rep: int, block: int, i: int) -> None:
        u, rel, otype = lookups[i]
        out = _budgeted(cfg, ("reads", name, "lookup"), lambda: timed(adapter.lookup, u, rel, otype))   # type: ignore[attr-defined]
        log.row(**cfg.tag, strategy=name, rep=rep, op="lookup", block=block, seq=i, user_id=u, relation=rel,
                object_type=otype, object_id="", expected="", depth="",
                result=len(out.result) if out.status == "ok" else "", correct="",   # type: ignore[arg-type]
                latency_ns=out.latency_ns, status=out.status, error=out.error)

    def run_expand(name: str, adapter: object, rep: int, block: int, i: int) -> None:
        rel, otype, oid = expands[i]
        out = _budgeted(cfg, ("reads", name, "expand"), lambda: timed(adapter.expand, rel, otype, oid))   # type: ignore[attr-defined]
        log.row(**cfg.tag, strategy=name, rep=rep, op="expand", block=block, seq=i, user_id="", relation=rel,
                object_type=otype, object_id=oid, expected="", depth="",
                result=len(out.result) if out.status == "ok" else "", correct="",   # type: ignore[arg-type]
                latency_ns=out.latency_ns, status=out.status, error=out.error)

    try:
        for rep in range(p.reps):
            conns = {name: timed_conn(p.statement_timeout_s) for name in cfg.available}
            try:
                adapters = {}
                for name, conn in conns.items():
                    adapters[name] = STRATEGIES[name](conn)
                    for i in range(p.warmup):                            # warm-up, not recorded
                        cfg.guard.check()
                        if cfg.budget.exhausted(("reads", name, "check")):
                            break
                        c = checks[i % len(checks)]
                        w = timed(adapters[name].check, c.user_id, c.relation, c.object_type, c.object_id)
                        cfg.budget.record(("reads", name, "check"), w.status)
                block = 0
                for runner, n in ((run_check, len(checks)), (run_lookup, len(lookups)), (run_expand, len(expands))):
                    for rng_ in _blocks(n, READ_BLOCK):
                        for name in rotated(cfg.available, rep + block):
                            for i in rng_:
                                runner(name, adapters[name], rep, block, i)
                        block += 1
            finally:
                for conn in conns.values():
                    conn.close()
    finally:
        log.close()


def _budgeted(cfg: Config, key: tuple[str, ...], run: Callable[[], Outcome]) -> Outcome:
    """Run one timed operation unless the configuration is over a cap (raises CapExceeded) or this
    (phase, strategy, operation) has used up its timeout budget (recorded as skipped)."""
    cfg.guard.check()
    if cfg.budget.exhausted(key):
        return Outcome(0, "skipped_after_timeouts",
                       error=f"{cfg.budget.limit} statement timeouts in {'/'.join(key)}")
    out = run()
    cfg.budget.record(key, out.status)
    if out.status == "cap_exceeded":
        cfg.guard.check()
    return out


def _apply(adapter: object, m: object) -> Outcome:
    return timed(getattr(adapter, m.method), *m.args)   # type: ignore[attr-defined]


def _undo(adapter: object, conn: psycopg.Connection, w: WriteOp) -> tuple[Outcome, str]:
    """Undo a write; if it fails (e.g. timeout), retry once without a statement timeout so the
    benchmark database returns to the loaded state. Raises if the retry fails too."""
    out = _apply(adapter, w.undo)
    if out.status == "ok":
        return out, "undo"
    if GUARD is not None and GUARD.reason is not None:
        GUARD.check()                            # CapExceeded or PowerLost: the configuration ends
    previous = conn.execute("SHOW statement_timeout").fetchone()
    conn.execute("SET statement_timeout = 0")
    try:
        retry = _apply(adapter, w.undo)
    finally:
        # Restore the session's own setting. (Before 2026-11-28 this ran RESET statement_timeout, which
        # restores the server default - no timeout - so later operations on the connection ran unbounded.)
        conn.execute("SELECT set_config('statement_timeout', %s, false)", (previous[0] if previous else "0",))
    if retry.status != "ok":
        raise RuntimeError(f"undo of {w} failed twice ({out.error}; {retry.error}); benchmark state is inconsistent")
    return retry, f"undo_retry_after_{out.status}"


def phase_writes(cfg: Config, writes: list[WriteOp]) -> None:
    log = CsvLog(cfg.raw / "writes.csv.gz", ["scale", "shape", "strategy", "rep", "op_type", "phase", "seq", "args",
                                          "latency_ns", "status", "tuples_inserted", "tuples_revoked",
                                          "derived_inserted", "derived_deleted", "error"])
    p = cfg.profile
    try:
        for rep in range(p.reps):
            for name in rotated(cfg.available, rep):
                with bench_conn(p.statement_timeout_s) as conn:
                    adapter = STRATEGIES[name](conn)
                    for i, w in enumerate(writes):
                        out = _budgeted(cfg, ("writes", name, w.kind), lambda: _apply(adapter, w.do))
                        log.row(**cfg.tag, strategy=name, rep=rep, op_type=w.kind, phase="do", seq=i,
                                args=json.dumps(w.do.args), latency_ns=out.latency_ns, status=out.status,
                                **mutation_columns(out.result), error=out.error)
                        if out.status != "ok":
                            continue                                   # rolled back: nothing to undo
                        undo, label = _undo(adapter, conn, w)
                        log.row(**cfg.tag, strategy=name, rep=rep, op_type=w.kind, phase=label, seq=i,
                                args=json.dumps(w.undo.args), latency_ns=undo.latency_ns, status=undo.status,
                                **mutation_columns(undo.result), error=undo.error)
    finally:
        log.close()


def phase_mixed(cfg: Config, checks: list[CheckOp], writes: list[WriteOp], oracle: Oracle) -> None:
    """Every check is labelled with the oracle's answer for the state it ran on: the loaded
    state, or the loaded state plus the pending write's "do" (labels computed outside the timed
    call). `correct` compares the strategy's answer with that label."""
    log = CsvLog(cfg.raw / "mixed.csv.gz", ["scale", "shape", "strategy", "ratio", "seq", "kind", "op_type", "phase",
                                         "expected", "result", "correct", "latency_ns", "status", "error"])
    p = cfg.profile
    views: dict[int, Oracle] = {}                      # id(write) -> oracle after its "do"

    def label(w: WriteOp | None, c: CheckOp) -> bool:
        if w is None:
            return c.expected
        if id(w) not in views:
            views.clear()                              # one pending write at a time
            views[id(w)] = oracle_after(oracle, w.do)
        return pending_label(views[id(w)], w.do, c)

    blank = {"expected": "", "result": "", "correct": ""}
    try:
        for r_index, ratio in enumerate(p.ratios):
            for name in rotated(cfg.available, r_index):
                with bench_conn(p.statement_timeout_s) as conn:
                    adapter = STRATEGIES[name](conn)
                    read_i = write_i = 0
                    pending: WriteOp | None = None             # a pair whose "do" has been applied
                    seq = 0
                    for seq in range(p.mixed_ops):
                        if (seq + 1) % (ratio + 1) == 0:       # write slot: alternate do / undo
                            if pending is None:
                                w = writes[write_i % len(writes)]
                                write_i += 1
                                out = _budgeted(cfg, ("mixed", name, str(ratio)), lambda: _apply(adapter, w.do))
                                pending = w if out.status == "ok" else None
                                log.row(**cfg.tag, strategy=name, ratio=ratio, seq=seq, kind="write",
                                        op_type=w.kind, phase="do", **blank, latency_ns=out.latency_ns,
                                        status=out.status, error=out.error)
                            else:
                                out, undo_label = _undo(adapter, conn, pending)
                                log.row(**cfg.tag, strategy=name, ratio=ratio, seq=seq, kind="write",
                                        op_type=pending.kind, phase=undo_label, **blank, latency_ns=out.latency_ns,
                                        status=out.status, error=out.error)
                                pending = None
                        else:
                            c = checks[read_i % len(checks)]
                            read_i += 1
                            out = _budgeted(cfg, ("mixed", name, str(ratio)),
                                            lambda: timed(adapter.check, c.user_id, c.relation, c.object_type,
                                                          c.object_id))
                            expected = label(pending, c)
                            log.row(**cfg.tag, strategy=name, ratio=ratio, seq=seq, kind="read", op_type="check",
                                    phase="pending_write" if pending is not None else "",
                                    expected=expected, result="" if out.status != "ok" else out.result,
                                    correct="" if out.status != "ok" else out.result == expected,
                                    latency_ns=out.latency_ns, status=out.status, error=out.error)
                    if pending is not None:                    # restore state; recorded as tail
                        out, undo_label = _undo(adapter, conn, pending)
                        log.row(**cfg.tag, strategy=name, ratio=ratio, seq=seq + 1, kind="write_tail",
                                op_type=pending.kind, phase=undo_label, **blank, latency_ns=out.latency_ns,
                                status=out.status, error=out.error)
    finally:
        log.close()


def phase_consistency(cfg: Config, graph: Graph) -> None:
    """A reader checks (probe user, viewer, document D) in a loop inside ONE transaction at the
    given isolation level, while a writer revokes the probe's only path (a direct grant) and
    commits. Times are nanoseconds since the start of each run."""
    log = CsvLog(cfg.raw / "consistency.csv.gz", ["scale", "shape", "strategy", "isolation", "event", "start_ns",
                                               "end_ns", "result", "status", "error"])
    p = cfg.profile
    doc = graph.documents[0]
    cfg.guard.check()
    try:
        with bench_conn(p.statement_timeout_s) as setup:
            row = setup.execute("SELECT public.create_user('consistency probe')").fetchone()
            assert row is not None
            probe = int(row[0])
        for name in cfg.available:
            for isolation in ("read committed", "repeatable read"):
                with bench_conn(p.statement_timeout_s) as wconn, \
                        bench_conn(p.statement_timeout_s, autocommit=False) as rconn:
                    writer, reader = STRATEGIES[name](wconn), STRATEGIES[name](rconn)
                    granted = writer.grant("document", doc, "viewer", "user", probe)
                    assert granted.tuples_inserted == 1, granted
                    rconn.execute(f"SET TRANSACTION ISOLATION LEVEL {isolation.upper()}")
                    base = time.perf_counter_ns()
                    events: list[dict[str, object]] = []
                    stop = threading.Event()

                    def read_loop() -> None:
                        while not stop.is_set():
                            t0 = time.perf_counter_ns() - base
                            out = timed(reader.check, probe, "viewer", "document", doc)
                            events.append(dict(event="check", start_ns=t0, end_ns=t0 + out.latency_ns,
                                               result=out.result, status=out.status, error=out.error))

                    thread = threading.Thread(target=read_loop)
                    thread.start()
                    time.sleep(p.consistency_seconds / 3)
                    t0 = time.perf_counter_ns() - base
                    out = timed(writer.revoke, "document", doc, "viewer", "user", probe)
                    events.append(dict(event="revoke_committed", start_ns=t0, end_ns=t0 + out.latency_ns,
                                       result=out.result.tuples_revoked if out.status == "ok" else "",   # type: ignore[union-attr]
                                       status=out.status, error=out.error))
                    time.sleep(p.consistency_seconds * 2 / 3)
                    stop.set()
                    thread.join()
                    rconn.commit()                            # end the reader's transaction
                    t0 = time.perf_counter_ns() - base
                    out = timed(reader.check, probe, "viewer", "document", doc)
                    events.append(dict(event="check_new_transaction", start_ns=t0, end_ns=t0 + out.latency_ns,
                                       result=out.result, status=out.status, error=out.error))
                    rconn.commit()
                    for e in sorted(events, key=lambda e: e["start_ns"]):   # type: ignore[arg-type,return-value]
                        log.row(**cfg.tag, strategy=name, isolation=isolation, **e)
    finally:
        log.close()


def phase_plans(cfg: Config, checks: list[CheckOp], lookups: list, expands: list,  # type: ignore[type-arg]
                writes: list[WriteOp]) -> None:
    """EXPLAIN (ANALYZE, BUFFERS) of the statements inside one call of each representative
    operation, via session-level auto_explain (no server configuration change)."""
    cfg.plans.mkdir(parents=True, exist_ok=True)
    allow = max((c for c in checks if c.expected), key=lambda c: c.depth or 0, default=None)
    deny = next((c for c in checks if not c.expected), None)
    grant = next(w for w in writes if w.kind == "grant_group_folder")
    for name in cfg.available:
        cfg.guard.check()
        with bench_conn(cfg.profile.statement_timeout_s) as conn:
            notices: list[str] = []
            conn.add_notice_handler(lambda d: notices.append(d.message_primary or ""))
            try:
                conn.execute("LOAD 'auto_explain'")
            except psycopg.Error as exc:
                (cfg.plans / f"{name}_UNAVAILABLE.txt").write_text(f"auto_explain unavailable: {exc}\n", encoding="utf-8")
                continue
            for setting in ("log_min_duration = 0", "log_analyze = on", "log_buffers = on", "log_timing = on",
                            "log_nested_statements = on", "log_level = 'notice'"):
                conn.execute(f"SET auto_explain.{setting}")
            adapter = STRATEGIES[name](conn)
            calls: list[tuple[str, Callable[[], object]]] = []
            if allow is not None:
                calls.append((f"check_allow_depth{allow.depth}",
                              lambda: adapter.check(allow.user_id, allow.relation, allow.object_type, allow.object_id)))
            if deny is not None:
                calls.append(("check_deny",
                              lambda: adapter.check(deny.user_id, deny.relation, deny.object_type, deny.object_id)))
            calls.append(("lookup", lambda: adapter.lookup(*lookups[0])))
            calls.append(("expand", lambda: adapter.expand(*expands[0])))
            calls.append(("grant_group_folder", lambda: getattr(adapter, grant.do.method)(*grant.do.args)))
            calls.append(("revoke_group_folder_undo", lambda: getattr(adapter, grant.undo.method)(*grant.undo.args)))
            for label, call in calls:
                notices.clear()
                out = timed(call)
                text = f"-- {name} {label}: status={out.status} {out.error}\n\n" + "\n\n".join(notices)
                (cfg.plans / f"{name}_{label}.txt").write_text(text + "\n", encoding="utf-8")


def phase_verify(cfg: Config) -> None:
    log = CsvLog(cfg.raw / "verify.csv", ["scale", "shape", "check", "status", "detail"])
    try:
        with bench_conn(cfg.profile.build_timeout_s) as conn:
            for name in ("rebac_closure", "rbac"):
                if name in cfg.available:
                    cfg.guard.check()
                    limit = cfg.profile.verify_max_build_s
                    if limit is not None and cfg.build_seconds.get(name, 0.0) > limit:
                        log.row(**cfg.tag, check=f"{name}_diff_empty", status="skipped",
                                detail=f"build took {cfg.build_seconds[name]:.0f} s > {limit} s; diff() costs about a rebuild")
                        continue
                    out = timed(STRATEGIES[name](conn).diff)
                    ok = out.status == "ok" and out.result == []
                    log.row(**cfg.tag, check=f"{name}_diff_empty", status="ok" if ok else "FAILED",
                            detail=out.error or (f"{len(out.result)} differences" if out.result else ""))  # type: ignore[arg-type]
            log.row(**cfg.tag, check="power_after", status="ok", detail=json.dumps(power_snapshot()))
    finally:
        log.close()


def run_config(scale: str, shape: str, profile: Profile, strategies: list[str], out: Path, base_seed: int,
               watchdog: PowerWatchdog | None = None) -> str:
    """Run one configuration. Returns "completed", or "infeasible" when a cap ended it early.
    Raises PowerLost when the watchdog saw the machine switch to battery (nothing is recorded as
    infeasible; the caller leaves the configuration unfinished)."""
    global GUARD
    tag = f"{scale}_{shape}"
    for d in (out / "raw" / tag, out / "plans" / tag):       # a re-run (e.g. after a crash) starts clean
        shutil.rmtree(d, ignore_errors=True)
    guard = Guard(profile.config_time_cap_s,
                  None if profile.disk_cap_gb is None else int(profile.disk_cap_gb * 2**30)).start()
    GUARD = guard
    if watchdog is not None:
        watchdog.current_guard, watchdog.current_config = guard, tag
        if watchdog.enforce and watchdog.on_battery:
            guard.trip_power("on battery at the start of the configuration")
    cfg = Config(scale, shape, profile, strategies, out / "raw" / tag, out / "plans" / tag, base_seed,
                 guard=guard, budget=TimeoutBudget(profile.timeout_skip_after))
    label = "generate"
    try:
        print(f"[{_ts()}] {tag}: generate", flush=True)
        graph = generate(shape, scale, base_seed)
        label = "load"
        print(f"[{_ts()}] {tag}: load ({len(graph.tuples)} tuples)", flush=True)
        phase_load(cfg, graph)
        label = "workloads"
        print(f"[{_ts()}] {tag}: workloads (available: {cfg.available})", flush=True)
        with connect("bench") as conn:
            namespace = load_namespace(conn)
        oracle = Oracle(namespace, [RelationTuple(*t, valid_from=datetime(2000, 1, 1, tzinfo=UTC))
                                    for t in graph.tuples])
        rng = random.Random(config_seed(base_seed, scale, shape) + 1)
        checks = build_checks(graph, oracle, profile.checks, rng)
        lookups = build_lookups(graph, profile.lookups, rng)
        expands = build_expands(graph, profile.expands, rng)
        writes = build_writes(graph, profile.writes_per_type, rng)
        save_checks(cfg, checks)
        guard.check()
        # plans last: its session loads auto_explain, which no timed phase may run with.
        for label, phase in (("reads", lambda: phase_reads(cfg, checks, lookups, expands)),
                             ("writes", lambda: phase_writes(cfg, writes)),
                             ("mixed", lambda: phase_mixed(cfg, checks, writes, oracle)),
                             ("consistency", lambda: phase_consistency(cfg, graph)),
                             ("plans", lambda: phase_plans(cfg, checks, lookups, expands, writes)),
                             ("verify", lambda: phase_verify(cfg) if profile.verify else None)):
            print(f"[{_ts()}] {tag}: {label}", flush=True)
            phase()
        status = "completed"
    except PowerLost as exc:
        print(f"[{_ts()}] {tag}: POWER LOST in {label}: {exc}; configuration abandoned", flush=True)
        raise
    except CapExceeded as exc:
        cfg.record_infeasible("config", "", label, str(exc), "phases from this one on did not complete")
        print(f"[{_ts()}] {tag}: INFEASIBLE in {label}: {exc}", flush=True)
        status = "infeasible"
    except Exception as exc:
        if guard.power_lost:                 # a statement cancelled by the power watchdog
            print(f"[{_ts()}] {tag}: POWER LOST in {label}: {guard.reason}; configuration abandoned", flush=True)
            raise PowerLost(guard.reason or "switched to battery") from exc
        raise
    finally:
        guard.stop()
        GUARD = None
        if watchdog is not None:
            watchdog.current_guard, watchdog.current_config = None, ""
    print(f"[{_ts()}] {tag}: {status}", flush=True)
    return status


def config_problems(raw: Path) -> list[str]:
    """Reasons to stop the run after a configuration: checks that disagree with their oracle
    label, operations that ended in status "error", and a failed derived-state verification.
    (Timeouts, depth-limit errors and caps are results, not problems.)"""
    problems: list[str] = []
    for name in ("reads.csv.gz", "mixed.csv.gz", "writes.csv.gz", "consistency.csv.gz"):
        path = raw / name
        if not path.exists():
            continue
        wrong = errors = 0
        with gzip.open(path, "rt", newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                wrong += row.get("correct") == "False"
                errors += row.get("status") == "error"
        if wrong:
            problems.append(f"{name}: {wrong} checks disagree with the oracle")
        if errors:
            problems.append(f"{name}: {errors} operations ended in status error")
    verify = raw / "verify.csv"
    if verify.exists():
        with verify.open(newline="", encoding="utf-8") as f:
            problems += [f"verify: {r['check']} FAILED ({r['detail']})" for r in csv.DictReader(f)
                         if r["status"] == "FAILED"]
    return problems


def run(out: Path, profile_name: str, scales: list[str], shapes: list[str], strategies: list[str],
        base_seed: int = 42, allow_battery: bool = False, resume: bool = False,
        power_probe: Callable[[], dict] | None = None, power_poll_s: float = 30.0) -> None:
    """Run every (scale, shape) configuration into the results directory `out`. With resume=True,
    configurations already finished (completed or infeasible) in out/progress.json are skipped; the
    rest run from scratch. Every output goes under `out` (see the module docstring). If the machine
    switches to battery (and allow_battery is False), the running configuration is abandoned and
    the run exits with SystemExit(POWER_LOST_EXIT); --resume continues it."""
    probe = power_probe or power_snapshot          # full reading: start check, env.json, progress
    watch_probe = power_probe or quick_power       # the watchdog's 30 s polls
    profile = PROFILES[profile_name]
    progress = Progress(out) if (out / "progress.json").exists() else None
    if progress is not None and progress.configs and not resume:
        raise SystemExit(f"{out} already holds a run ({len(progress.configs)} configurations finished); "
                         "pass --resume to continue it or choose another --results-dir")
    power = probe()
    if not power.get("on_ac", True) and not allow_battery:
        raise SystemExit("refusing to benchmark on battery power (pass --allow-battery to record anyway)")
    with connect("bench") as conn:
        unapplied = unapplied_settings(conn)
    if unapplied:
        raise SystemExit(f"refusing to benchmark: server settings not applied yet: {unapplied} (restart PostgreSQL)")
    out.mkdir(parents=True, exist_ok=True)
    tee = _Tee(sys.stdout, out / "logs" / f"run_{'_'.join(scales)}.log")
    stdout, sys.stdout = sys.stdout, tee           # type: ignore[assignment]
    try:
        _run(out, profile_name, profile, scales, shapes, strategies, base_seed, allow_battery, resume,
             progress, probe, watch_probe, power_poll_s)
    finally:
        sys.stdout = stdout
        tee.close()


def _run(out: Path, profile_name: str, profile: Profile, scales: list[str], shapes: list[str],
         strategies: list[str], base_seed: int, allow_battery: bool, resume: bool, progress: Progress | None,
         probe: Callable[[], dict], watch_probe: Callable[[], dict], power_poll_s: float) -> None:
    print(f"[{_ts()}] RUN start: profile {profile_name}, scales {scales}, shapes {shapes}, resume {resume}",
          flush=True)
    progress = progress or Progress(out)
    env_path = out / "env.json"
    if resume and env_path.exists():
        env = json.loads(env_path.read_text(encoding="utf-8"))
        env.setdefault("resumed", []).append(capture_env(profile_name, profile, base_seed))
    else:
        env = capture_env(profile_name, profile, base_seed)
    env["run"] = {"scales": scales, "shapes": shapes, "strategies": strategies, "allow_battery": allow_battery}
    env_path.write_text(json.dumps(env, indent=2, default=str) + "\n", encoding="utf-8")
    progress.start_segment({"resume": resume, "power": probe()})
    first_start = datetime.fromisoformat(str(progress.data["segments"][0]["started_at"])).astimezone()   # type: ignore[index]
    watchdog = PowerWatchdog(watch_probe, out / "power_log.csv", power_poll_s, enforce=not allow_battery).start()
    try:
        _run_configs(out, profile, scales, shapes, strategies, base_seed, progress, watchdog)
    except PowerLost as exc:
        env["power_lost"] = {"at": datetime.now(UTC).isoformat(), "reason": str(exc)}
        env["power_at_end"] = probe()
        (out / "env.json").write_text(json.dumps(env, indent=2, default=str) + "\n", encoding="utf-8")
        print(f"[{_ts()}] RUN stopped: {exc}. Re-run the same command with --resume on mains power.", flush=True)
        raise SystemExit(POWER_LOST_EXIT) from exc
    finally:
        if watchdog is not None:
            watchdog.stop()
        export_power_events(out, first_start.replace(tzinfo=None))
    env["finished_at"] = datetime.now(UTC).isoformat()
    env["power_at_end"] = probe()
    (out / "env.json").write_text(json.dumps(env, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"[{_ts()}] RUN finished", flush=True)


def _run_configs(out: Path, profile: Profile, scales: list[str], shapes: list[str], strategies: list[str],
                 base_seed: int, progress: Progress, watchdog: PowerWatchdog | None) -> None:
    for scale in scales:
        for shape in shapes:
            if shape not in SHAPES:
                raise ValueError(f"unknown shape {shape!r}")
            tag = f"{scale}_{shape}"
            if progress.finished(tag):
                print(f"[{_ts()}] {tag}: already {progress.configs[tag]['status']}, skipped", flush=True)
                continue
            if watchdog is not None:
                watchdog.check()             # on battery between configurations: stop before starting
            status = run_config(scale, shape, profile.for_scale(scale), strategies, out, base_seed, watchdog)
            problems = config_problems(out / "raw" / tag)
            if problems:                # not marked finished: --resume re-runs it once fixed
                raise SystemExit(f"{tag}: stopping the run: " + "; ".join(problems))
            progress.mark(tag, status)

