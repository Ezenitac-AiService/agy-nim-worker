"""Unit tests for append-only usage.jsonl logger (TDD Red)."""

from __future__ import annotations

import json
from pathlib import Path

from nim_worker.usage_log import UsageRecord, append_usage_record


def test_appends_jsonl_without_secrets_or_prompts(tmp_path: Path) -> None:
    secret = "nvapi-must-never-appear"
    rec = UsageRecord(
        interface="mcp",
        operation="ask",
        model="z-ai/glm-5.3-flash",
        success=True,
        retries=1,
        http_status=200,
        duration_ms=123,
        prompt_tokens=50,
        completion_tokens=20,
    )
    log_path = append_usage_record(tmp_path, rec, secrets=[secret])
    lines = log_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    parsed = json.loads(lines[0])
    assert parsed["interface"] == "mcp"
    assert parsed["operation"] == "ask"
    assert parsed["prompt_tokens"] == 50
    assert parsed["completion_tokens"] == 20
    assert secret not in lines[0]
    assert "prompt" not in parsed or parsed.get("prompt") is None
    assert "api_key" not in parsed
