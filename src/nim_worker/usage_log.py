"""Append-only JSONL usage logger with secret masking."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
from typing import Iterable, Literal

from nim_worker.credentials import mask_secrets


@dataclass(frozen=True)
class UsageRecord:
    """Single usage telemetry line written to usage.jsonl."""

    interface: Literal["mcp", "skill", "core"]
    operation: Literal["status", "ask", "tdd-green"]
    model: str | None
    success: bool
    retries: int
    http_status: int | None
    duration_ms: int
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


def append_usage_record(
    state_dir: Path,
    record: UsageRecord,
    secrets: Iterable[str | None] = (),
) -> Path:
    """Append a UsageRecord as a single masked JSONL line under flock."""
    state_dir.mkdir(parents=True, exist_ok=True)
    log_path = state_dir / "usage.jsonl"
    line = mask_secrets(json.dumps(asdict(record), ensure_ascii=False), secrets) + "\n"
    with open(log_path, "a", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            fh.write(line)
            fh.flush()
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    return log_path
