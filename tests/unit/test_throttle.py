"""Unit tests for short-lived fcntl.flock slot-reservation throttler (TDD Red)."""

from __future__ import annotations

import time
from pathlib import Path

from nim_worker.throttle import acquire_call_slot


def test_enforces_min_interval_and_releases_lock_before_sleep(tmp_path: Path) -> None:
    lock_path = tmp_path / "throttle.lock"
    t0 = time.monotonic()
    acquire_call_slot(lock_path, min_interval_seconds=0.15)
    acquire_call_slot(lock_path, min_interval_seconds=0.15)
    elapsed = time.monotonic() - t0
    assert elapsed >= 0.14
    assert lock_path.exists()
