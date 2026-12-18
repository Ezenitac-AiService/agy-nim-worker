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


def is_nvidia_nim_url(base_url: str) -> bool:
    """Return True strictly when base_url targets an official NVIDIA NIM domain."""
    from urllib.parse import urlparse

    host = (urlparse(base_url).hostname or "").strip().lower()
    return host == "nvidia.com" or host.endswith(".nvidia.com")


def load_credentials_for_profile(cfg: object) -> tuple[CredentialSource, str | None]:
    """Resolve credentials with strict domain pinning (NVIDIA key ONLY for *.nvidia.com or legacy nim mock)."""
    base_url = str(getattr(cfg, "base_url", ""))
    config_dir = Path(getattr(cfg, "config_dir", Path.home() / ".config" / "nim-worker"))
    api_key_required = bool(getattr(cfg, "api_key_required", True))
    api_key_env = getattr(cfg, "api_key_env", None)
    profile_name = str(getattr(cfg, "profile", "nim"))
    network_scope = str(getattr(cfg, "network_scope", "public_https"))

    if is_nvidia_nim_url(base_url) or (profile_name == "nim" and network_scope == "loopback" and api_key_required):
        if api_key_env:
            custom_val = os.environ.get(str(api_key_env), "").strip()
            if custom_val:
                return CredentialSource(configured=True, source="env"), custom_val
        return load_credentials(config_dir)

    # Non-NVIDIA endpoint (local/LAN/Groq/etc.): NEVER read NVIDIA_API_KEY or config_dir/api_key
    if api_key_env:
        custom_val = os.environ.get(str(api_key_env), "").strip()
        if custom_val:
            return CredentialSource(configured=True, source="env"), custom_val
        if api_key_required:
            return (
                CredentialSource(
                    configured=False,
                    source="none",
                    error=f"Environment variable {api_key_env} is required for profile",
                ),
                None,
            )

    if not api_key_required:
        return CredentialSource(configured=True, source="none"), None

    return (
        CredentialSource(
            configured=False,
            source="none",
            error="Non-NIM profile requires api_key_env or api_key_required=False",
        ),
        None,
    )
