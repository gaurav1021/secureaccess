"""Run control for long benchmark runs: caps, timeout budgets, and resumable progress.

Purpose (Phase 7 requirements):
  * Guard          per-configuration time and disk caps. A watchdog thread polls
                   elapsed wall-clock time and pg_database_size(secureaccess_bench);
                   when a cap is exceeded it records the reason and cancels the
                   harness's backends (pg_cancel_backend), so a long statement (e.g. a
                   closure rebuild) stops promptly. The harness then records the
                   affected work as INFEASIBLE instead of waiting.
  * TimeoutBudget  after `limit` statement timeouts of one (phase, strategy, operation),
                   that strategy's remaining operations of the kind are recorded as
                   skipped_after_timeouts rather than run (each would take the full
                   statement timeout).
  * Progress       progress.json in the output directory lists finished configurations
                   (completed or infeasible), so a crashed run resumes with the next
                   configuration; an unfinished configuration is re-run from scratch.

Known limitations:
- Caps are checked every `poll_s` seconds, so a cap can be overshot by that much
  (plus the time a cancelled statement takes to stop).
- Wall-clock time includes any machine standby (the environment guard records power state).
"""

from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import psycopg

from secureaccess.db import connect


def _size(n: int) -> str:
    return f"{n / 2**30:.2f} GB" if n >= 2**30 else f"{n / 2**20:.0f} MB"


class CapExceeded(RuntimeError):
    """A per-configuration cap was exceeded; the rest of the configuration is infeasible."""


class Guard:
    """Watchdog for one configuration's time and disk caps."""

    def __init__(self, time_cap_s: float | None, disk_cap_bytes: int | None, poll_s: float = 5.0) -> None:
        self.time_cap_s, self.disk_cap_bytes, self.poll_s = time_cap_s, disk_cap_bytes, poll_s
        self.started = time.monotonic()
        self.reason: str | None = None
        self.max_db_bytes = 0
        self._pids: set[int] = set()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # -- lifecycle ---------------------------------------------------------------------
    def start(self) -> Guard:
        if self.time_cap_s is not None or self.disk_cap_bytes is not None:
            self._thread = threading.Thread(target=self._loop, name="cap-guard", daemon=True)
            self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=30)

    # -- harness side ------------------------------------------------------------------
    def register(self, conn: psycopg.Connection) -> None:
        with self._lock:
            self._pids.add(conn.info.backend_pid)

    def elapsed_s(self) -> float:
        return time.monotonic() - self.started

    def remaining_s(self) -> float | None:
        return None if self.time_cap_s is None else max(1.0, self.time_cap_s - self.elapsed_s())

    def check(self) -> None:
        if self.reason is not None:
            raise CapExceeded(self.reason)

    def clear_disk(self) -> None:
        """After freeing space (e.g. dropping an infeasible strategy's rows), resume disk watching."""
        if self.reason is not None and self.reason.startswith("disk"):
            self.reason = None

    # -- watchdog -----------------------------------------------------------------------
    def db_size(self, conn: psycopg.Connection) -> int:
        row = conn.execute("SELECT pg_database_size(current_database())").fetchone()
        return int(row[0]) if row else 0

    def _loop(self) -> None:
        with connect("bench", autocommit=True) as conn:
            while not self._stop.wait(self.poll_s):
                if self.reason is not None:
                    continue
                size = self.db_size(conn)
                self.max_db_bytes = max(self.max_db_bytes, size)
                if self.time_cap_s is not None and self.elapsed_s() > self.time_cap_s:
                    self._trip(conn, f"time cap {self.time_cap_s:.0f} s exceeded")
                elif self.disk_cap_bytes is not None and size > self.disk_cap_bytes:
                    self._trip(conn, f"disk cap {_size(self.disk_cap_bytes)} exceeded (database {_size(size)})")

    def _trip(self, conn: psycopg.Connection, reason: str) -> None:
        self.reason = reason
        with self._lock:
            pids = list(self._pids)
        for pid in pids:
            conn.execute("SELECT pg_cancel_backend(%s)", (pid,))


@dataclass
class TimeoutBudget:
    """Counts statement timeouts per key; a key is exhausted at `limit` timeouts (None = never)."""

    limit: int | None
    counts: dict[tuple[str, ...], int] = field(default_factory=dict)

    def record(self, key: tuple[str, ...], status: str) -> None:
        if status == "timeout":
            self.counts[key] = self.counts.get(key, 0) + 1

    def exhausted(self, key: tuple[str, ...]) -> bool:
        return self.limit is not None and self.counts.get(key, 0) >= self.limit


class Progress:
    """progress.json: finished configurations of a run, written atomically after each one."""

    def __init__(self, out: Path) -> None:
        self.path = out / "progress.json"
        self.data: dict[str, object] = (json.loads(self.path.read_text(encoding="utf-8"))
                                        if self.path.exists() else {"configs": {}, "segments": []})

    @property
    def configs(self) -> dict[str, dict[str, object]]:
        return self.data["configs"]   # type: ignore[return-value]

    def finished(self, tag: str) -> bool:
        return tag in self.configs

    def start_segment(self, info: dict[str, object]) -> None:
        self.data["segments"].append({"started_at": datetime.now(UTC).isoformat(), **info})   # type: ignore[union-attr]
        self._save()

    def mark(self, tag: str, status: str, detail: str = "") -> None:
        self.configs[tag] = {"status": status, "finished_at": datetime.now(UTC).isoformat(), "detail": detail}
        self._save()

    def _save(self) -> None:
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, self.path)
