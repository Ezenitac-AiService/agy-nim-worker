"""Unit tests for CredentialSource loading, 0600 enforcement, and masking (TDD Red)."""

from __future__ import annotations

import os
from pathlib import Path
import pytest

from nim_worker.credentials import load_credentials, mask_secrets


def test_loads_from_env_first(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-secret-env-token-123456")
    cred, secret = load_credentials(tmp_path)
    assert cred.configured is True
    assert cred.source == "env"
    assert secret == "nvapi-secret-env-token-123456"
    assert "nvapi-secret-env-token-123456" not in repr(cred)
    assert "nvapi-secret-env-token-123456" not in str(cred)


def test_loads_from_0600_api_key_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    key_file = tmp_path / "api_key"
    key_file.write_text("nvapi-secret-file-token-987654\n", encoding="utf-8")
    os.chmod(key_file, 0o600)

    cred, secret = load_credentials(tmp_path)
    assert cred.configured is True
    assert cred.source == "file"
    assert cred.key_file_mode == "0o600"
    assert secret == "nvapi-secret-file-token-987654"
    assert "nvapi-secret-file-token-987654" not in repr(cred)


def test_rejects_wider_permissions_than_0600(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    key_file = tmp_path / "api_key"
    key_file.write_text("nvapi-secret-exposed-0644", encoding="utf-8")
    os.chmod(key_file, 0o644)

    cred, secret = load_credentials(tmp_path)
    assert cred.configured is False
    assert cred.source == "invalid_permissions"
    assert secret is None
    assert cred.error is not None
    assert "chmod 600" in cred.error
    assert "nvapi-secret-exposed-0644" not in cred.error


def test_rejects_empty_or_whitespace_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NVIDIA_API_KEY", "   \n  ")
    cred, secret = load_credentials(tmp_path)
    assert cred.configured is False
    assert cred.source == "none"
    assert secret is None


def test_mask_secrets_redacts_registered_tokens() -> None:
    secret = "nvapi-very-secret-value-abcdef"
    masked = mask_secrets(f"Authorization: Bearer {secret} failed", [secret])
    assert secret not in masked
    assert "***REDACTED***" in masked
