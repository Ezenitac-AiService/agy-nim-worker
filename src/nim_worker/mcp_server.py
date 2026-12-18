"""Standalone stdio MCP server exposing nim_status, nim_ask, nim_tdd_green, and nim_tdd_batch."""

from __future__ import annotations

import json
import logging
import sys
from typing import Any

from nim_worker.core import run_ask, run_status, run_tdd_batch, run_tdd_green

# Strictly route all logging to stderr so stdout remains pure JSON-RPC.
logging.basicConfig(stream=sys.stderr, level=logging.WARNING)

try:
    from mcp.server.mcpserver import MCPServer as _ServerClass
except ImportError:  # pragma: no cover - fallback for mcp SDK v1
    from mcp.server.fastmcp import FastMCP as _ServerClass  # type: ignore[no-redef]

mcp = _ServerClass("nim-worker")


@mcp.tool()
def nim_status(model: str | None = None, profile: str | None = None) -> str:
    """Check endpoint reachability, credential status/0600 permissions, and model count."""
    return json.dumps(run_status(model=model, profile=profile, interface="mcp"), ensure_ascii=False)


@mcp.tool()
def nim_ask(
    prompt: str,
    repo_root: str,
    context_files: list[str] | None = None,
    output_path: str | None = None,
    model: str | None = None,
    reasoning_effort: str | None = None,
    profile: str | None = None,
) -> str:
    """Send prompt + safe context_files to worker endpoint, writing directly to output_path when provided."""
    return json.dumps(
        run_ask(
            prompt=prompt,
            repo_root=repo_root,
            context_files=context_files,
            output_path=output_path,
            model=model,
            reasoning_effort=reasoning_effort,
            profile=profile,
            interface="mcp",
        ),
        ensure_ascii=False,
    )


@mcp.tool()
def nim_tdd_green(
    task_spec: str,
    test_files: list[str],
    target_file: str,
    test_command: str,
    repo_root: str,
    context_files: list[str] | None = None,
    max_tokens: int = 4096,
    model: str | None = None,
    reasoning_effort: str | None = None,
    profile: str | None = None,
) -> str:
    """Run autonomous TDD Green loop (up to 3 iterations) with SHA-256 test integrity & <=1KB summary."""
    return json.dumps(
        run_tdd_green(
            task_spec=task_spec,
            test_files=test_files,
            target_file=target_file,
            test_command=test_command,
            repo_root=repo_root,
            context_files=context_files,
            max_tokens=max_tokens,
            model=model,
            reasoning_effort=reasoning_effort,
            profile=profile,
            interface="mcp",
        ),
        ensure_ascii=False,
    )


@mcp.tool()
def nim_tdd_batch(
    tasks: list[dict[str, Any]],
    repo_root: str,
    fail_fast: bool = False,
    batch_timeout_seconds: float = 180.0,
    model: str | None = None,
    profile: str | None = None,
    reasoning_effort: str | None = None,
) -> str:
    """Run 1-10 TDD Green tasks in one batch call (default 180s 5-min-cache-TTL-safe timeout, <=1KB/task summary)."""
    return json.dumps(
        run_tdd_batch(
            tasks=tasks,
            repo_root=repo_root,
            fail_fast=fail_fast,
            batch_timeout_seconds=batch_timeout_seconds,
            model=model,
            profile=profile,
            reasoning_effort=reasoning_effort,
            interface="mcp",
        ),
        ensure_ascii=False,
    )


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
