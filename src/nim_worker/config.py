"""Configuration loader, Provider-Agnostic profiles, and strict URL scope validator."""

from __future__ import annotations

from dataclasses import dataclass
import ipaddress
import json
import os
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

NetworkScope = Literal["loopback", "private_lan", "public_https"]

_RFC1918_NETWORKS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
)


class ConfigError(ValueError):
    """Raised when worker configuration is invalid."""


@dataclass(frozen=True)
class WorkerProfile:
    """Named backend profile metadata (data-model.md §1)."""

    name: str
    base_url: str
    default_model: str | None = None
    api_key_required: bool = True
    api_key_env: str | None = None
    min_interval_seconds: float = 2.0
    max_tokens_cap: int | None = None
    allow_private_lan_http: bool = False
    network_scope: NetworkScope = "public_https"
    is_local: bool = False


@dataclass(frozen=True)
class WorkerConfig:
    """Runtime configuration for nim-worker (supports named profiles + legacy flat config)."""

    base_url: str = "https://integrate.api.nvidia.com/v1"
    model: str | None = None
    timeout_seconds: float = 60.0
    min_interval_seconds: float = 2.0
    max_http_retries: int = 3
    max_tdd_iterations: int = 3
    test_timeout_seconds: float = 120.0
    config_dir: Path = Path.home() / ".config" / "nim-worker"
    state_dir: Path = Path.home() / ".local" / "state" / "nim-worker"
    profile: str = "nim"
    network_scope: NetworkScope = "public_https"
    is_local: bool = False
    api_key_required: bool = True
    api_key_env: str | None = None
    max_tokens_cap: int | None = None
    allow_private_lan_http: bool = False
    active_profile_info: WorkerProfile | None = None


def classify_and_validate_base_url(
    url: str, *, allow_private_lan_http: bool = False
) -> tuple[str, NetworkScope]:
    """Validate base_url and derive read-only network_scope (strict RFC 1918, blocks link-local)."""
    cleaned = url.strip().rstrip("/")
    parsed = urlparse(cleaned)
    hostname = (parsed.hostname or "").strip().lower()
    if not parsed.netloc or not hostname:
        raise ConfigError(f"Unsupported or insecure base_url: {url!r}")

    # Check literal IP classification first (strictly reject link-local cloud metadata 169.254.0.0/16)
    is_loopback = hostname in {"localhost", "127.0.0.1", "::1"}
    is_rfc1918 = False
    try:
        ip_obj = ipaddress.ip_address(hostname)
        if ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_unspecified:
            raise ConfigError(f"Forbidden link-local or special IP in base_url: {url!r}")
        if ip_obj.is_loopback:
            is_loopback = True
        elif isinstance(ip_obj, ipaddress.IPv4Address) and any(
            ip_obj in net for net in _RFC1918_NETWORKS
        ):
            is_rfc1918 = True
    except ValueError:
        pass  # Hostname is a DNS name, not a literal IP

    if is_loopback:
        if parsed.scheme in {"http", "https"}:
            return cleaned, "loopback"
        raise ConfigError(f"Unsupported scheme for loopback base_url: {url!r}")

    if is_rfc1918:
        if parsed.scheme == "https":
            return cleaned, "private_lan"
        if parsed.scheme == "http" and allow_private_lan_http:
            return cleaned, "private_lan"
        raise ConfigError(
            f"Plaintext HTTP to private LAN {url!r} requires allow_private_lan_http=True"
        )

    if parsed.scheme == "https":
        return cleaned, "public_https"
    raise ConfigError(f"Unsupported or insecure base_url: {url!r}")


def _validate_base_url(url: str) -> str:
    cleaned, _ = classify_and_validate_base_url(url, allow_private_lan_http=False)
    return cleaned


def load_config(
    model_override: str | None = None,
    profile: str | None = None,
) -> WorkerConfig:
    """Load WorkerConfig from defaults, config.json (flat or named profiles), and env overrides."""
    config_dir = Path(
        os.environ.get("NIM_CONFIG_DIR") or (Path.home() / ".config" / "nim-worker")
    ).expanduser()
    state_dir = Path(
        os.environ.get("NIM_STATE_DIR") or (Path.home() / ".local" / "state" / "nim-worker")
    ).expanduser()

    raw: dict[str, object] = {}
    config_file = config_dir / "config.json"
    if config_file.exists():
        try:
            loaded = json.loads(config_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ConfigError(f"Failed to parse {config_file}: {exc}") from exc
        if not isinstance(loaded, dict):
            raise ConfigError(f"Expected JSON object in {config_file}")
        raw = loaded

    profiles_raw = raw.get("profiles")
    requested_profile = (
        (profile.strip() if profile else None)
        or (os.environ.get("NIM_PROFILE", "").strip() or None)
        or (str(raw["active_profile"]).strip() if raw.get("active_profile") else None)
        or "nim"
    )

    prof_dict: dict[str, object] = {}
    if isinstance(profiles_raw, dict) and profiles_raw:
        if requested_profile in profiles_raw:
            candidate = profiles_raw[requested_profile]
            if not isinstance(candidate, dict):
                raise ConfigError(f"Profile {requested_profile!r} must be a JSON object")
            prof_dict = candidate
        elif profile is not None or os.environ.get("NIM_PROFILE"):
            raise ConfigError(f"Unknown profile {requested_profile!r} in {config_file}")

    allow_private_lan_http = bool(
        prof_dict.get("allow_private_lan_http", raw.get("allow_private_lan_http", False))
    )
    base_url_raw = (
        os.environ.get("NIM_BASE_URL")
        or prof_dict.get("base_url")
        or raw.get("base_url")
        or "https://integrate.api.nvidia.com/v1"
    )
    base_url, network_scope = classify_and_validate_base_url(
        str(base_url_raw), allow_private_lan_http=allow_private_lan_http
    )
    is_local = network_scope in {"loopback", "private_lan"}

    env_model = os.environ.get("NIM_MODEL", "").strip() or None
    prof_model_raw = prof_dict.get("default_model") or prof_dict.get("model")
    prof_model = str(prof_model_raw).strip() if prof_model_raw else None
    cfg_model = str(raw["model"]).strip() if raw.get("model") else None
    model = (model_override.strip() if model_override else None) or env_model or prof_model or cfg_model

    timeout_seconds = float(
        os.environ.get("NIM_TIMEOUT_SECONDS")
        or prof_dict.get("timeout_seconds", raw.get("timeout_seconds", 60.0))
    )
    default_interval = 0.0 if is_local else 2.0
    if os.environ.get("NIM_MIN_INTERVAL_SECONDS") is not None:
        min_interval_seconds = float(os.environ["NIM_MIN_INTERVAL_SECONDS"])
    elif "min_interval_seconds" in prof_dict:
        min_interval_seconds = float(prof_dict["min_interval_seconds"])  # type: ignore[arg-type]
    elif "min_interval_seconds" in raw:
        min_interval_seconds = float(raw["min_interval_seconds"])  # type: ignore[arg-type]
    else:
        min_interval_seconds = default_interval

    max_http_retries = int(prof_dict.get("max_http_retries", raw.get("max_http_retries", 3)))
    max_tdd_iterations = int(prof_dict.get("max_tdd_iterations", raw.get("max_tdd_iterations", 3)))
    test_timeout_seconds = float(
        prof_dict.get("test_timeout_seconds", raw.get("test_timeout_seconds", 120.0))
    )

    default_key_required = True if requested_profile == "nim" else (not is_local)
    api_key_required = bool(
        prof_dict.get("api_key_required", raw.get("api_key_required", default_key_required))
    )
    api_key_env_raw = prof_dict.get("api_key_env", raw.get("api_key_env"))
    api_key_env = str(api_key_env_raw).strip() if api_key_env_raw else None

    cap_raw = prof_dict.get("max_tokens_cap", raw.get("max_tokens_cap"))
    max_tokens_cap = int(cap_raw) if cap_raw is not None else None

    if timeout_seconds <= 0:
        raise ConfigError("timeout_seconds must be > 0")
    if min_interval_seconds < 0:
        raise ConfigError("min_interval_seconds must be >= 0")
    if not (0 <= max_http_retries <= 5):
        raise ConfigError("max_http_retries must be between 0 and 5")
    if not (1 <= max_tdd_iterations <= 5):
        raise ConfigError("max_tdd_iterations must be between 1 and 5")
    if test_timeout_seconds <= 0:
        raise ConfigError("test_timeout_seconds must be > 0")
    if max_tokens_cap is not None and max_tokens_cap < 256:
        raise ConfigError("max_tokens_cap must be >= 256")

    profile_info = WorkerProfile(
        name=requested_profile,
        base_url=base_url,
        default_model=prof_model or cfg_model,
        api_key_required=api_key_required,
        api_key_env=api_key_env,
        min_interval_seconds=min_interval_seconds,
        max_tokens_cap=max_tokens_cap,
        allow_private_lan_http=allow_private_lan_http,
        network_scope=network_scope,
        is_local=is_local,
    )

    return WorkerConfig(
        base_url=base_url,
        model=model,
        timeout_seconds=timeout_seconds,
        min_interval_seconds=min_interval_seconds,
        max_http_retries=max_http_retries,
        max_tdd_iterations=max_tdd_iterations,
        test_timeout_seconds=test_timeout_seconds,
        config_dir=config_dir,
        state_dir=state_dir,
        profile=requested_profile,
        network_scope=network_scope,
        is_local=is_local,
        api_key_required=api_key_required,
        api_key_env=api_key_env,
        max_tokens_cap=max_tokens_cap,
        allow_private_lan_http=allow_private_lan_http,
        active_profile_info=profile_info,
    )
