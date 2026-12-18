"""Non-destructive backup and merge helper for ~/.gemini/config/mcp_config.json."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys
from typing import Any


class McpConfigError(RuntimeError):
    """Raised when mcp_config.json cannot be safely parsed or merged."""


def merge_mcp_config(
    config_path: Path | None = None,
    python_exe: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Safely back up and merge the standalone 'nim-worker' stdio entry into mcp_config.json."""
    target = (config_path or (Path.home() / ".gemini" / "config" / "mcp_config.json")).expanduser()
    py = python_exe or sys.executable
    entry = {
        "command": py,
        "args": ["-m", "nim_worker.mcp_server"],
    }

    backup_path: str | None = None
    data: dict[str, Any] = {}

    if target.exists():
        raw = target.read_text(encoding="utf-8")
        if raw.strip() == "":
            # Empty (0-byte or whitespace) file: back up then initialize safely.
            data = {"mcpServers": {}}
        else:
            try:
                loaded = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise McpConfigError(f"Corrupted JSON in {target}; aborting without changes: {exc}") from exc
            if not isinstance(loaded, dict):
                raise McpConfigError(f"Expected JSON object in {target}; aborting without changes")
            data = loaded

        if not dry_run:
            ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = target.with_name(f"{target.name}.bak.{ts}")
            shutil.copy2(target, backup)
            backup_path = str(backup)
    else:
        data = {"mcpServers": {}}

    servers = data.get("mcpServers")
    if servers is None:
        servers = {}
        data["mcpServers"] = servers
    elif not isinstance(servers, dict):
        raise McpConfigError(f"'mcpServers' in {target} is not a JSON object; aborting")

    servers["nim-worker"] = entry
    rendered = json.dumps(data, indent=2, ensure_ascii=False) + "\n"

    if not dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered, encoding="utf-8")

    return {
        "target": str(target),
        "backup_path": backup_path,
        "dry_run": dry_run,
        "entry": {"nim-worker": entry},
        "preview": rendered,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Merge nim-worker into ~/.gemini/config/mcp_config.json")
    parser.add_argument("--config-path", type=Path, default=None)
    parser.add_argument("--python-exe", type=str, default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    result = merge_mcp_config(config_path=args.config_path, python_exe=args.python_exe, dry_run=args.dry_run)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
