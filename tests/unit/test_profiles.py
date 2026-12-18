"""Offline TDD unit tests for Provider-Agnostic profiles & credential pinning (T003)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nim_worker.config import ConfigError, WorkerProfile, load_config
from nim_worker.credentials import load_credentials_for_profile


def _write_cfg(cfg_dir: Path, data: dict) -> None:
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "config.json").write_text(json.dumps(data), encoding="utf-8")


def test_legacy_flat_config_backward_compatible(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg_dir = tmp_path / "cfg"
    _write_cfg(cfg_dir, {"model": "qwen/qwen4-35b-a3b", "min_interval_seconds": 2.0})
    monkeypatch.setenv("NIM_CONFIG_DIR", str(cfg_dir))
    monkeypatch.delenv("NIM_PROFILE", raising=False)
    monkeypatch.delenv("NIM_BASE_URL", raising=False)
    monkeypatch.delenv("NIM_MODEL", raising=False)

    cfg = load_config()
    assert cfg.profile == "nim"
    assert cfg.network_scope == "public_https"
    assert cfg.is_local is False
    assert cfg.api_key_required is True
    assert cfg.model == "qwen/qwen4-35b-a3b"
    assert cfg.max_tokens_cap is None


def test_named_profiles_nim_groq_local_team_gpu(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg_dir = tmp_path / "cfg"
    _write_cfg(
        cfg_dir,
        {
            "active_profile": "nim",
            "profiles": {
                "nim": {
                    "base_url": "https://integrate.api.nvidia.com/v1",
                    "default_model": "qwen/qwen4-35b-a3b",
                    "min_interval_seconds": 2.0,
                },
                "groq": {
                    "base_url": "https://api.groq.com/openai/v1",
                    "default_model": "openai/gpt-oss-120b",
                    "api_key_env": "GROQ_API_KEY",
                    "min_interval_seconds": 8.0,
                    "max_tokens_cap": 2048,
                },
                "local": {
                    "base_url": "http://127.0.0.1:11434/v1",
                    "default_model": "gemma4:e4b",
                    "api_key_required": False,
                    "min_interval_seconds": 0.0,
                },
                "team_gpu": {
                    "base_url": "http://192.168.1.50:11434/v1",
                    "default_model": "gemma4:12b",
                    "api_key_required": False,
                    "allow_private_lan_http": True,
                    "min_interval_seconds": 0.0,
                    "max_tokens_cap": 3072,
                },
            },
        },
    )
    monkeypatch.setenv("NIM_CONFIG_DIR", str(cfg_dir))
    monkeypatch.delenv("NIM_PROFILE", raising=False)
    monkeypatch.delenv("NIM_BASE_URL", raising=False)
    monkeypatch.delenv("NIM_MODEL", raising=False)

    c_groq = load_config(profile="groq")
    assert c_groq.profile == "groq"
    assert c_groq.network_scope == "public_https"
    assert c_groq.is_local is False
    assert c_groq.max_tokens_cap == 2048
    assert c_groq.api_key_env == "GROQ_API_KEY"
    assert c_groq.min_interval_seconds == 8.0

    c_local = load_config(profile="local")
    assert c_local.profile == "local"
    assert c_local.network_scope == "loopback"
    assert c_local.is_local is True
    assert c_local.api_key_required is False

    c_lan = load_config(profile="team_gpu")
    assert c_lan.profile == "team_gpu"
    assert c_lan.network_scope == "private_lan"
    assert c_lan.is_local is True
    assert c_lan.max_tokens_cap == 3072
    assert isinstance(c_lan.active_profile_info, WorkerProfile)


def test_ssrf_and_plaintext_http_rejections(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg_dir = tmp_path / "cfg"
    monkeypatch.setenv("NIM_CONFIG_DIR", str(cfg_dir))
    monkeypatch.delenv("NIM_PROFILE", raising=False)
    monkeypatch.delenv("NIM_BASE_URL", raising=False)

    # 1. Public plaintext HTTP rejected
    _write_cfg(cfg_dir, {"profiles": {"bad": {"base_url": "http://example.com/v1"}}})
    with pytest.raises(ConfigError):
        load_config(profile="bad")

    # 2. Private LAN HTTP rejected WITHOUT allow_private_lan_http=True
    _write_cfg(cfg_dir, {"profiles": {"lan_no_opt": {"base_url": "http://192.168.1.50:11434/v1"}}})
    with pytest.raises(ConfigError):
        load_config(profile="lan_no_opt")

    # 3. Cloud metadata link-local 169.254.169.254 MUST be rejected EVEN WITH allow_private_lan_http=True
    _write_cfg(
        cfg_dir,
        {
            "profiles": {
                "ssrf_meta": {
                    "base_url": "http://169.254.169.254/v1",
                    "allow_private_lan_http": True,
                }
            }
        },
    )
    with pytest.raises(ConfigError):
        load_config(profile="ssrf_meta")


def test_nvidia_api_key_never_sent_to_non_nim_endpoints(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg_dir = tmp_path / "cfg"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    key_file = cfg_dir / "api_key"
    key_file.write_text("nvapi-SECRET-NVIDIA-ONLY\n", encoding="utf-8")
    key_file.chmod(0o600)

    _write_cfg(
        cfg_dir,
        {
            "profiles": {
                "nim": {"base_url": "https://integrate.api.nvidia.com/v1"},
                "groq": {
                    "base_url": "https://api.groq.com/openai/v1",
                    "api_key_env": "GROQ_API_KEY",
                    "api_key_required": True,
                },
                "local": {
                    "base_url": "http://127.0.0.1:11434/v1",
                    "api_key_required": False,
                },
            }
        },
    )
    monkeypatch.setenv("NIM_CONFIG_DIR", str(cfg_dir))
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-ENV-NVIDIA-ONLY")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("NIM_BASE_URL", raising=False)

    # NIM receives NVIDIA_API_KEY
    src_nim, key_nim = load_credentials_for_profile(load_config(profile="nim"))
    assert src_nim.configured is True
    assert key_nim == "nvapi-ENV-NVIDIA-ONLY"

    # Groq WITHOUT GROQ_API_KEY must NOT fall back to NVIDIA_API_KEY!
    src_groq_missing, key_groq_missing = load_credentials_for_profile(load_config(profile="groq"))
    assert src_groq_missing.configured is False
    assert key_groq_missing is None

    # Groq WITH GROQ_API_KEY resolves GROQ_API_KEY only
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_groq_key")
    src_groq, key_groq = load_credentials_for_profile(load_config(profile="groq"))
    assert src_groq.configured is True
    assert key_groq == "gsk_test_groq_key"

    # Local with api_key_required=False returns configured=True and key=None (never NVIDIA key!)
    src_local, key_local = load_credentials_for_profile(load_config(profile="local"))
    assert src_local.configured is True
    assert key_local is None
