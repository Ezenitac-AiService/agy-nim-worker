"""Path confinement, sensitive file filtering, fence stripping, and command whitelisting."""

from __future__ import annotations

import fnmatch
from pathlib import Path
import re
import shlex


class SecurityError(ValueError):
    """Raised when a path, file pattern, or command violates security policy."""


SENSITIVE_NAME_PATTERNS = (
    ".env*",
    "*.pem",
    "*.key",
    "*secret*",
    "*credential*",
    "id_rsa*",
    "id_ed25519*",
    "id_dsa*",
    "*.p12",
    "*.pfx",
)

ALLOWED_RUNNERS: dict[tuple[str, ...], set[str]] = {
    ("pytest",): {"-q", "-v", "-vv", "-x", "-s", "--tb=short", "--tb=line", "--tb=no", "--maxfail=1"},
    ("python", "-m", "pytest"): {"-q", "-v", "-vv", "-x", "-s", "--tb=short", "--tb=line", "--tb=no", "--maxfail=1"},
    ("python3", "-m", "pytest"): {"-q", "-v", "-vv", "-x", "-s", "--tb=short", "--tb=line", "--tb=no", "--maxfail=1"},
    ("npm", "test"): set(),
    ("cargo", "test"): {"--quiet", "-q", "--nocapture"},
    ("go", "test"): {"-v", "-short"},
}

SHELL_META_CHARS = (";", "&&", "||", "|", "`", "$(", ">", "<", "\n", "\r")


def _matches_sensitive_name(path: Path) -> bool:
    for part in path.parts:
        lower = part.lower()
        for pat in SENSITIVE_NAME_PATTERNS:
            if fnmatch.fnmatch(lower, pat):
                return True
    return False


def resolve_repo_path(repo_root: Path, candidate: str | Path) -> Path:
    """Resolve candidate path and ensure it stays strictly inside repo_root (symlinks resolved)."""
    root_resolved = repo_root.resolve()
    raw_path = Path(candidate)
    if ".." in raw_path.parts:
        raise SecurityError(f"Parent traversal ('..') is forbidden: {candidate}")
    if raw_path.is_absolute():
        resolved = raw_path.resolve()
    else:
        resolved = (root_resolved / raw_path).resolve()

    try:
        resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise SecurityError(f"Path escapes repo_root ({root_resolved}): {candidate}") from exc
    return resolved


def validate_context_file(repo_root: Path, candidate: str | Path) -> Path:
    """Validate that a context/test file is inside repo_root and not sensitive (including symlink targets)."""
    root_resolved = repo_root.resolve()
    raw_path = Path(candidate)
    if ".." in raw_path.parts:
        raise SecurityError(f"Parent traversal ('..') is forbidden: {candidate}")
    unfollowed = raw_path if raw_path.is_absolute() else (root_resolved / raw_path)
    if _matches_sensitive_name(unfollowed.relative_to(root_resolved) if unfollowed.is_absolute() and str(unfollowed).startswith(str(root_resolved)) else raw_path):
        raise SecurityError(f"Sensitive file blocked: {candidate}")

    resolved = resolve_repo_path(root_resolved, candidate)
    rel_resolved = resolved.relative_to(root_resolved)
    if _matches_sensitive_name(rel_resolved):
        raise SecurityError(f"Sensitive file target blocked: {candidate}")
    if not resolved.exists() or not resolved.is_file():
        raise SecurityError(f"Context/test file does not exist: {candidate}")
    return resolved


def strip_single_code_fence(text: str) -> str:
    """Strip outer single markdown code fence if the entire response is wrapped in one."""
    stripped = text.strip()
    match = re.fullmatch(r"```[a-zA-Z0-9_+-]*\r?\n(.*?)\r?\n?```", stripped, flags=re.DOTALL)
    if match:
        inner = match.group(1)
        return inner if inner.endswith("\n") else inner + "\n"
    return text


def validate_test_command(command: str, repo_root: Path) -> list[str]:
    """Parse and validate a whitelisted test command for shell=False execution."""
    if not command or not command.strip():
        raise SecurityError("test_command cannot be empty")
    for meta in SHELL_META_CHARS:
        if meta in command:
            raise SecurityError(f"Shell metacharacter {meta!r} is forbidden in test_command")

    try:
        tokens = shlex.split(command)
    except ValueError as exc:
        raise SecurityError(f"Invalid test_command syntax: {exc}") from exc
    if not tokens:
        raise SecurityError("test_command cannot be empty")

    matched_prefix: tuple[str, ...] | None = None
    for prefix in sorted(ALLOWED_RUNNERS, key=len, reverse=True):
        if tuple(tokens[: len(prefix)]) == prefix:
            matched_prefix = prefix
            break
    if matched_prefix is None:
        raise SecurityError(f"Test runner not in whitelist: {tokens[0]!r}")

    allowed_flags = ALLOWED_RUNNERS[matched_prefix]
    for arg in tokens[len(matched_prefix) :]:
        if arg.startswith("-"):
            if arg not in allowed_flags:
                raise SecurityError(f"Disallowed flag {arg!r} for runner {' '.join(matched_prefix)}")
        else:
            resolve_repo_path(repo_root, arg)

    return tokens
