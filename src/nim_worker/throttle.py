"""Short-lived fcntl.flock slot-reservation throttler for multi-process RPM safety."""

from __future__ import annotations

import fcntl
from pathlib import Path
import time


def acquire_call_slot(lock_path: Path, min_interval_seconds: float) -> float:
    """Reserve the next call slot under flock, release immediately, then sleep outside the lock."""
    if min_interval_seconds <= 0:
        return 0.0

    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "a+", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            fh.seek(0)
            raw = fh.read().strip()
            last_reserved = float(raw) if raw else 0.0
            now = time.monotonic()
            # Use wall clock (time.time) for cross-process consistency.
            wall_now = time.time()
            next_slot = max(wall_now, last_reserved + min_interval_seconds)
            fh.seek(0)
            fh.truncate()
            fh.write(f"{next_slot:.6f}")
            fh.flush()
            wait_seconds = max(0.0, next_slot - wall_now)
            _ = now
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

    if wait_seconds > 0:
        time.sleep(wait_seconds)
    return wait_seconds
