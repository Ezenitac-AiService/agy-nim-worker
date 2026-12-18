"""Integration tests for worker_core.run_status (TDD Red)."""

from __future__ import annotations

import os
from pathlib import Path
import pytest

from nim_worker.core import run_status
from tests.integration.mock_nim_server import MockNimServer, MockNimState


def test_status_valid_0600_key_and_models(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg_dir = tmp_path / "cfg"
    state_dir = tmp_path / "state"
    cfg_dir.mkdir()
    key_file = cfg_dir / "api_key"
    secret = "nvapi-status-secret-0600"
    key_file.write_text(secret, encoding="utf-8")
    os.chmod(key_file, 0o600)

    with MockNimServer() as srv:
        monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
        monkeypatch.setenv("NIM_CONFIG_DIR", str(cfg_dir))
        monkeypatch.setenv("NIM_STATE_DIR", str(state_dir))
        monkeypatch.setenv("NIM_BASE_URL", srv.base_url)
        monkeypatch.setenv("NIM_MODEL", "z-ai/glm-5.3-flash")
        monkeypatch.setenv("NIM_MIN_INTERVAL_SECONDS", "0")

        res = run_status(interface="core")
        assert res["ok"] is True
        assert res["endpoint_reachable"] is True
        assert res["auth_configured"] is True
        assert res["auth_source"] == "file"
        assert res["key_file_mode"] == "0o600"
        assert res["available_models_count"] == 3
        assert res["configured_model"] == "z-ai/glm-5.3-flash"
        assert secret not in str(res)


def test_status_rejects_0644_key_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg_dir = tmp_path / "cfg"
    state_dir = tmp_path / "state"
    cfg_dir.mkdir()
    key_file = cfg_dir / "api_key"
    secret = "nvapi-bad-perms-0644"
    key_file.write_text(secret, encoding="utf-8")
    os.chmod(key_file, 0o644)

    with MockNimServer() as srv:
        monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
        monkeypatch.setenv("NIM_CONFIG_DIR", str(cfg_dir))
        monkeypatch.setenv("NIM_STATE_DIR", str(state_dir))
        monkeypatch.setenv("NIM_BASE_URL", srv.base_url)

        res = run_status(interface="core")
        assert res["ok"] is False
        assert res["auth_configured"] is False
        assert res["auth_source"] == "invalid_permissions"
        assert "chmod 600" in (res["error"] or "")
        assert secret not in str(res)


def test_status_endpoint_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg_dir = tmp_path / "cfg"
    state_dir = tmp_path / "state"
    cfg_dir.mkdir()
    state = MockNimState(models_status=503)
    with MockNimServer(state) as srv:
        monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-env-ok")
        monkeypatch.setenv("NIM_CONFIG_DIR", str(cfg_dir))
        monkeypatch.setenv("NIM_STATE_DIR", str(state_dir))
        monkeypatch.setenv("NIM_BASE_URL", srv.base_url)
        monkeypatch.setenv("NIM_MIN_INTERVAL_SECONDS", "0")

        res = run_status(interface="core")
        assert res["ok"] is False
        assert res["endpoint_reachable"] is False
        assert "nvapi-env-ok" not in str(res)
