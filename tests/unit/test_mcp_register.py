"""Unit tests for non-destructive mcp_config.json backup & merge (TDD Red)."""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from nim_worker.mcp_register import McpConfigError, merge_mcp_config


def test_creates_new_config_when_missing(tmp_path: Path) -> None:
    cfg_path = tmp_path / "mcp_config.json"
    res = merge_mcp_config(cfg_path, python_exe="/path/to/.venv/bin/python")
    assert res["backup_path"] is None
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    assert "nim-worker" in data["mcpServers"]
    assert "NVIDIA_API_KEY" not in json.dumps(data)


def test_initializes_empty_0byte_file_with_backup(tmp_path: Path) -> None:
    cfg_path = tmp_path / "mcp_config.json"
    cfg_path.write_text("", encoding="utf-8")
    res = merge_mcp_config(cfg_path, python_exe="/path/to/.venv/bin/python")
    assert res["backup_path"] is not None
    assert Path(res["backup_path"]).exists()
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    assert "nim-worker" in data["mcpServers"]


def test_preserves_existing_servers_and_creates_backup(tmp_path: Path) -> None:
    cfg_path = tmp_path / "mcp_config.json"
    original = {"mcpServers": {"existing-tool": {"command": "node", "args": ["srv.js"]}}}
    cfg_path.write_text(json.dumps(original), encoding="utf-8")

    res = merge_mcp_config(cfg_path, python_exe="/path/to/.venv/bin/python")
    assert res["backup_path"] is not None
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    assert data["mcpServers"]["existing-tool"] == original["mcpServers"]["existing-tool"]
    assert "nim-worker" in data["mcpServers"]


def test_aborts_on_corrupted_non_empty_json(tmp_path: Path) -> None:
    cfg_path = tmp_path / "mcp_config.json"
    cfg_path.write_text("{broken json", encoding="utf-8")
    with pytest.raises(McpConfigError):
        merge_mcp_config(cfg_path, python_exe="/path/to/.venv/bin/python")
    assert cfg_path.read_text(encoding="utf-8") == "{broken json"
