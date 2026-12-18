"""Credential loading, 0600 permission enforcement, and secret masking."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import stat
from typing import Iterable, Literal


@dataclass(frozen=True)
class CredentialSource:
    """Safe metadata describing API key resolution without holding the secret."""

    configured: bool
    source: Literal["env", "file", "none", "invalid_permissions"]
    key_file_path: str | None = None
    key_file_mode: str | None = None
    error: str | None = None


def mask_secrets(text: str, secrets: Iterable[str | None]) -> str:
    """Replace any non-empty secret values in text with a redaction marker."""
    result = text
    for secret in secrets:
        if secret and len(secret.strip()) > 0:
            result = result.replace(secret.strip(), "***REDACTED***")
    return result


def load_credentials(config_dir: Path) -> tuple[CredentialSource, str | None]:
    """Load API key from NVIDIA_API_KEY env or 0600-restricted config_dir/api_key."""
    env_key = os.environ.get("NVIDIA_API_KEY", "").strip()
    if env_key:
        return CredentialSource(configured=True, source="env"), env_key

    key_file = config_dir / "api_key"
    if not key_file.exists():
        return (
            CredentialSource(
                configured=False,
                source="none",
                key_file_path=str(key_file),
                error=f"NVIDIA_API_KEY not set and {key_file} not found",
            ),
            None,
        )

    mode = stat.S_IMODE(key_file.stat().st_mode)
    mode_str = oct(mode)
    if mode & 0o177 != 0:
        return (
            CredentialSource(
                configured=False,
                source="invalid_permissions",
                key_file_path=str(key_file),
                key_file_mode=mode_str,
                error=f"Insecure permissions {mode_str} on {key_file}; run `chmod 600 {key_file}`",
            ),
            None,
        )

    try:
        file_key = key_file.read_text(encoding="utf-8").strip()
    except OSError as exc:
        return (
            CredentialSource(
                configured=False,
                source="none",
                key_file_path=str(key_file),
                key_file_mode=mode_str,
                error=f"Failed to read {key_file}: {exc}",
            ),
            None,
        )

    if not file_key:
        return (
            CredentialSource(
                configured=False,
                source="none",
                key_file_path=str(key_file),
                key_file_mode=mode_str,
                error=f"API key file {key_file} is empty",
            ),
            None,
        )

    return (
        CredentialSource(
            configured=True,
            source="file",
            key_file_path=str(key_file),
            key_file_mode=mode_str,
        ),
        file_key,
    )
