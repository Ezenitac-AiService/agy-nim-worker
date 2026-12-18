"""Configuration loader and validator for agy-nim-worker."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
from urllib.parse import urlparse


class ConfigError(ValueError):
    """Raised when worker configuration is invalid."""


@dataclass(frozen=True)
class WorkerConfig:
    """Runtime configuration for nim-worker."""

    base_url: str = "https://integrate.api.nvidia.com/v1"
    model: str | None = None
    timeout_seconds: float = 60.0
    min_interval_seconds: float = 2.0
    max_http_retries: int = 3
    max_tdd_iterations: int = 3
    test_timeout_seconds: float = 120.0
    config_dir: Path = Path.home() / ".config" / "nim-worker"
    state_dir: Path = Path.home() / ".local" / "state" / "nim-worker"


def _validate_base_url(url: str) -> str:
    cleaned = url.strip().rstrip("/")
    parsed = urlparse(cleaned)
    if parsed.scheme == "https" and parsed.netloc:
        return cleaned
    if parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost", "::1"}:
        return cleaned
    raise ConfigError(f"Unsupported or insecure base_url: {url!r}")


def load_config(model_override: str | None = None) -> WorkerConfig:
    """Load WorkerConfig from defaults, config.json, and environment overrides."""
    config_dir = Path(os.environ.get("NIM_CONFIG_DIR") or (Path.home() / ".config" / "nim-worker")).expanduser()
    state_dir = Path(os.environ.get("NIM_STATE_DIR") or (Path.home() / ".local" / "state" / "nim-worker")).expanduser()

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

    base_url_raw = os.environ.get("NIM_BASE_URL") or raw.get("base_url") or "https://integrate.api.nvidia.com/v1"
    base_url = _validate_base_url(str(base_url_raw))

    env_model = os.environ.get("NIM_MODEL", "").strip() or None
    cfg_model = str(raw["model"]).strip() if raw.get("model") else None
    model = (model_override.strip() if model_override else None) or env_model or cfg_model

    timeout_seconds = float(os.environ.get("NIM_TIMEOUT_SECONDS") or raw.get("timeout_seconds", 60.0))
    min_interval_seconds = float(
        os.environ.get("NIM_MIN_INTERVAL_SECONDS")
        if os.environ.get("NIM_MIN_INTERVAL_SECONDS") is not None
        else raw.get("min_interval_seconds", 2.0)
    )
    max_http_retries = int(raw.get("max_http_retries", 3))
    max_tdd_iterations = int(raw.get("max_tdd_iterations", 3))
    test_timeout_seconds = float(raw.get("test_timeout_seconds", 120.0))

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
    )
