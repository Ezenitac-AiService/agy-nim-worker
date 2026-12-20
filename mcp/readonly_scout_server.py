"""Optional thin MCP v2 stdio adapter for readonly-scout (v0.2, 009-readonly-scout)."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

try:
    from mcp.server.mcpserver import MCPServer
except ImportError:  # pragma: no cover
    from mcp.server import MCPServer  # type: ignore[no-redef]

SCRIPTS_DIR = Path(
    os.getenv("SCOUT_SCRIPTS_DIR")
    or Path(__file__).resolve().parents[1] / ".agents/skills/readonly-scout/scripts"
).resolve()
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from scout import run_explore, run_log_summary, run_status  # noqa: E402

ALLOWED_PROFILES = ("local", "nim-cloud")
TOTAL_DEADLINE_SEC = 120  # lock(<=15s) subset total(120s) < mcp timeoutSeconds(150s)

mcp = MCPServer("readonly-scout")


def _dump(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False)


def _err(code: str, msg: str) -> str:
    return _dump({"ok": False, "error_code": code, "deadline_exceeded": False, "message": msg})


def _invoke(fn, profile: str, **kwargs) -> str:
    if profile not in ALLOWED_PROFILES:
        return _err("INVALID_PROFILE", "profile은 'local' 또는 'nim-cloud'만 허용됩니다.")
    try:
        return _dump(fn(profile=profile, **kwargs))
    except Exception as exc:
        return _err("ADAPTER_ERROR", f"내부 오류({type(exc).__name__}). 상세 확인 후 직접 탐색하세요.")


@mcp.tool()
async def scout_explore(
    repo_root: str,
    question: str,
    profile: str = "local",
    scope: str = ".",
    max_turns: int = 5,
) -> str:
    """Read-only glob/rg/read_lines exploration for unknown locations across a repo."""
    return await asyncio.to_thread(
        _invoke,
        run_explore,
        profile,
        repo_root=repo_root,
        question=question,
        scope=scope,
        max_turns=max(1, min(max_turns, 5)),
        total_deadline_sec=TOTAL_DEADLINE_SEC,
    )


@mcp.tool()
async def scout_log_summary(
    repo_root: str,
    log_path: str,
    question: str,
    profile: str = "local",
    max_turns: int = 2,
) -> str:
    """Summarize large failure logs (~150+ lines) using error anchors and deduplication."""
    return await asyncio.to_thread(
        _invoke,
        run_log_summary,
        profile,
        repo_root=repo_root,
        log_path=log_path,
        question=question,
        max_turns=max(1, min(max_turns, 3)),
        total_deadline_sec=TOTAL_DEADLINE_SEC,
    )


@mcp.tool()
async def scout_status(profile: str = "local") -> str:
    """Manual check only: endpoint reachability and key permission status (no key value)."""
    return await asyncio.to_thread(_invoke, run_status, profile)


if __name__ == "__main__":
    mcp.run(transport="stdio")
