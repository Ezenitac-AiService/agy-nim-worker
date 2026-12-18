"""Unit tests for WorkerConfig loading and validation (TDD Red)."""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from nim_worker.config import ConfigError, load_config


def test_defaults_when_no_file_or_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NIM_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.delenv("NIM_BASE_URL", raising=False)
    monkeypatch.delenv("NIM_MODEL", raising=False)

    cfg = load_config()
    assert cfg.base_url == "https://integrate.api.nvidia.com/v1"
    assert cfg.model is None
    assert cfg.timeout_seconds == 60.0
    assert cfg.min_interval_seconds == 2.0
    assert cfg.max_http_retries == 3
    assert cfg.max_tdd_iterations == 3
    assert cfg.test_timeout_seconds == 120.0
    assert cfg.config_dir == tmp_path / "cfg"
    assert cfg.state_dir == tmp_path / "state"


def test_config_json_and_env_override_precedence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg_dir = tmp_path / "cfg"
    cfg_dir.mkdir()
    (cfg_dir / "config.json").write_text(
        json.dumps(
            {
                "base_url": "https://custom.nim.example/v1/",
                "model": "z-ai/glm-5.3-flash",
                "timeout_seconds": 45.0,
                "min_interval_seconds": 2.5,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("NIM_CONFIG_DIR", str(cfg_dir))
    monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv("NIM_MODEL", "nvidia/nemotron-3-ultra-550b-a55b")

    cfg = load_config()
    assert cfg.base_url == "https://custom.nim.example/v1"
    assert cfg.model == "nvidia/nemotron-3-ultra-550b-a55b"
    assert cfg.timeout_seconds == 45.0
    assert cfg.min_interval_seconds == 2.5


def test_rejects_insecure_non_local_http_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NIM_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv("NIM_BASE_URL", "http://remote.example.com/v1")

    with pytest.raises(ConfigError):
        load_config()


def test_allows_localhost_http_for_offline_mock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NIM_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv("NIM_BASE_URL", "http://127.0.0.1:9999/v1/")

    cfg = load_config()
    assert cfg.base_url == "http://127.0.0.1:9999/v1"


def test_rejects_invalid_numeric_bounds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg_dir = tmp_path / "cfg"
    cfg_dir.mkdir()
    (cfg_dir / "config.json").write_text(json.dumps({"timeout_seconds": 0}), encoding="utf-8")
    monkeypatch.setenv("NIM_CONFIG_DIR", str(cfg_dir))

    with pytest.raises(ConfigError):
        load_config()
