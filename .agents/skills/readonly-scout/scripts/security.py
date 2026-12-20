"""Stdlib-only security controls for readonly-scout (009-readonly-scout)."""

from __future__ import annotations

import fcntl
import fnmatch
import ipaddress
import re
import secrets
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler

SENSITIVE_GLOBS = (
    ".env",
    ".env*",
    "*.pem",
    "*.key",
    "*secret*",
    "*credential*",
    "id_rsa*",
    "id_ed25519*",
    "api_key",
    "nim_api_key",
    "groq_api_key",
)

DEFAULT_EXCLUDED_DIRS = frozenset({".git", "node_modules", ".venv", "__pycache__", "dist", "build"})

_RFC1918_NETWORKS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
)

_SECRET_PATTERNS = (
    re.compile(r"nvapi-[A-Za-z0-9_-]{8,}"),
    re.compile(r"gsk_[A-Za-z0-9_-]{8,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"AIza[0-9A-Za-z_-]{12,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"xoxb-[A-Za-z0-9-]+"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{12,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?:postgres|mysql|mongodb|redis)://[^\s\"']+"),
)

_CLOSE_TAG_RE = re.compile(r"</?\s*untrusted_scout_[a-zA-Z0-9_]*\s*>", re.IGNORECASE)


class ScoutSecurityError(ValueError):
    """Raised when a path, URL, or security policy check fails."""


class NoRedirectHandler(HTTPRedirectHandler):
    """Prevent urllib from automatically following HTTP 3xx redirects."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


def resolve_repo_path(repo_root: Path, rel_path: str) -> Path:
    """Resolve rel_path strictly inside repo_root (blocks .., abs paths, external symlinks)."""
    if not rel_path or "\x00" in rel_path:
        raise ScoutSecurityError("Invalid empty or NUL path")
    candidate = Path(rel_path)
    if candidate.is_absolute():
        raise ScoutSecurityError(f"Absolute path forbidden: {rel_path!r}")
    root_real = repo_root.resolve()
    target_real = (root_real / candidate).resolve()
    try:
        target_real.relative_to(root_real)
    except ValueError as exc:
        raise ScoutSecurityError(f"Path escapes repo_root: {rel_path!r}") from exc
    return target_real


def is_sensitive_filename(name: str) -> bool:
    low = Path(name).name.lower()
    return any(fnmatch.fnmatch(low, pat.lower()) for pat in SENSITIVE_GLOBS)


def validate_endpoint_url(
    url: str, *, profile: str, allow_private_lan_http: bool = False
) -> str:
    """Validate endpoint URL per profile (loopback / strict RFC 1918 LAN / HTTPS)."""
    cleaned = url.strip().rstrip("/")
    parsed = urlparse(cleaned)
    host = (parsed.hostname or "").strip().lower()
    if not parsed.netloc or not host:
        raise ScoutSecurityError(f"Invalid endpoint URL: {url!r}")

    if profile == "nim-cloud":
        if parsed.scheme != "https":
            raise ScoutSecurityError("nim-cloud profile strictly requires https://")
        return cleaned

    # local profile: loopback always allowed; strict RFC 1918 only with opt-in; link-local rejected
    is_loopback = host in {"127.0.0.1", "localhost", "::1"}
    is_rfc1918 = False
    try:
        ip_obj = ipaddress.ip_address(host)
        if ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_unspecified:
            raise ScoutSecurityError(f"Forbidden link-local/special IP: {host!r}")
        if ip_obj.is_loopback:
            is_loopback = True
        elif isinstance(ip_obj, ipaddress.IPv4Address) and any(
            ip_obj in net for net in _RFC1918_NETWORKS
        ):
            is_rfc1918 = True
    except ValueError:
        pass

    if is_loopback and parsed.scheme in {"http", "https"}:
        return cleaned
    if is_rfc1918 and (parsed.scheme == "https" or (parsed.scheme == "http" and allow_private_lan_http)):
        return cleaned
    raise ScoutSecurityError(f"Disallowed local endpoint URL: {url!r}")


def scrub_secrets(text: str) -> tuple[str, int]:
    """Mask known secret/URI patterns and return (scrubbed_text, match_count)."""
    count = 0
    result = text
    for pat in _SECRET_PATTERNS:
        result, n = pat.subn("***REDACTED***", result)
        count += n
    return result, count


def wrap_untrusted_nonce(body: str) -> tuple[str, str]:
    """Wrap untrusted output in a per-call random nonce boundary tag."""
    tag = f"untrusted_scout_{secrets.token_hex(6)}"
    sanitized = _CLOSE_TAG_RE.sub("[TAG_REMOVED]", body).replace(tag, "[TAG_REMOVED]")
    return tag, f"<{tag}>\n{sanitized}\n</{tag}>"


@contextmanager
def acquire_lock_nb(lock_path: Path, max_wait_sec: float) -> Iterator[float]:
    """Acquire an exclusive flock via non-blocking polling within max_wait_sec."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    deadline = t0 + max(0.0, max_wait_sec)
    fh = lock_path.open("a+", encoding="utf-8")
    acquired = False
    try:
        while True:
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                acquired = True
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise TimeoutError("LOCK_TIMEOUT")
                time.sleep(0.05)
        yield round(time.monotonic() - t0, 3)
    finally:
        if acquired:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        fh.close()
