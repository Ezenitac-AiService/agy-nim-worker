"""Offline TDD tests for optional v0.2 mcp/readonly_scout_server.py adapter (009-readonly-scout)."""

from __future__ import annotations

import asyncio
import io
import json
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
MCP_DIR = REPO_ROOT / "mcp"
if str(MCP_DIR) not in sys.path:
    sys.path.insert(0, str(MCP_DIR))


def _import_adapter():
    import readonly_scout_server  # type: ignore[import-not-found]

    return readonly_scout_server


def test_list_tools_and_invalid_profile_and_exception_masking(monkeypatch: pytest.MonkeyPatch) -> None:
    srv = _import_adapter()
    tools = asyncio.run(srv.mcp.list_tools())
    names = {t.name for t in tools}
    assert names == {"scout_explore", "scout_log_summary", "scout_status"}

    # Invalid profile returns INVALID_PROFILE JSON
    raw_bad = asyncio.run(srv.scout_explore(repo_root=".", question="q", profile="invalid"))
    bad = json.loads(raw_bad)
    assert bad["ok"] is False
    assert bad["error_code"] == "INVALID_PROFILE"

    # Simulated exception MUST NOT leak str(exc) (only type name)
    def boom(**kwargs):
        raise RuntimeError("SECRET_TOKEN_NVAPI_LEAK_12345")

    monkeypatch.setattr(srv, "run_explore", boom)
    raw_err = asyncio.run(srv.scout_explore(repo_root=".", question="q", profile="local"))
    err = json.loads(raw_err)
    assert err["ok"] is False
    assert err["error_code"] == "ADAPTER_ERROR"
    assert "RuntimeError" in err["message"]
    assert "SECRET_TOKEN_NVAPI_LEAK_12345" not in raw_err


def test_non_blocking_asyncio_to_thread_and_zero_stdout_and_nonce(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    srv = _import_adapter()

    def slow_explore(**kwargs):
        time.sleep(0.35)
        return {
            "ok": True,
            "profile": "local",
            "mode": "explore",
            "untrusted_tag": "untrusted_scout_abcdef123456",
            "result": "<untrusted_scout_abcdef123456>\nok\n</untrusted_scout_abcdef123456>",
            "notice": "untrusted",
        }

    monkeypatch.setattr(srv, "run_explore", slow_explore)

    async def _run():
        buf = io.StringIO()
        with redirect_stdout(buf):
            task = asyncio.create_task(srv.scout_explore(repo_root=".", question="q", profile="local"))
            t0 = time.monotonic()
            await asyncio.sleep(0.05)
            elapsed_tick = time.monotonic() - t0
            out = await task
        return buf.getvalue(), elapsed_tick, json.loads(out)

    leaked_stdout, tick, payload = asyncio.run(_run())
    assert leaked_stdout == ""
    assert tick < 0.25  # Event loop remained responsive while slow_explore ran in thread
    assert payload["untrusted_tag"] == "untrusted_scout_abcdef123456"
    assert "<untrusted_scout_abcdef123456>" in payload["result"]
