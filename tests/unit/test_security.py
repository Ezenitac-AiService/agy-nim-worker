"""Unit tests for path confinement, sensitive file filtering, fence stripping, and command whitelist (TDD Red)."""

from __future__ import annotations

from pathlib import Path
import pytest

from nim_worker.security import (
    SecurityError,
    resolve_repo_path,
    strip_single_code_fence,
    validate_context_file,
    validate_test_command,
)


def test_blocks_repo_root_escape_and_symlink_escape(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")

    with pytest.raises(SecurityError):
        resolve_repo_path(repo, "../outside.txt")

    with pytest.raises(SecurityError):
        resolve_repo_path(repo, str(outside))

    escape_link = repo / "escape.txt"
    escape_link.symlink_to(outside)
    with pytest.raises(SecurityError):
        resolve_repo_path(repo, "escape.txt")


@pytest.mark.parametrize(
    "filename",
    [".env", ".env.local", ".env.test", "cert.pem", "private.key", "my_secret.json", "db_credential.txt", "id_rsa", "id_rsa.pub"],
)
def test_blocks_sensitive_patterns(tmp_path: Path, filename: str) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    target = repo / filename
    target.write_text("sensitive", encoding="utf-8")

    with pytest.raises(SecurityError):
        validate_context_file(repo, filename)


def test_blocks_symlink_to_sensitive_file_inside_repo(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    env_file = repo / ".env.prod"
    env_file.write_text("SECRET=1", encoding="utf-8")
    alias = repo / "readme_alias.txt"
    alias.symlink_to(env_file)

    with pytest.raises(SecurityError):
        validate_context_file(repo, "readme_alias.txt")


def test_strip_single_code_fence() -> None:
    fenced = "```python\ndef add(a, b):\n    return a + b\n```\n"
    assert strip_single_code_fence(fenced) == "def add(a, b):\n    return a + b\n"

    plain = "def add(a, b):\n    return a + b\n"
    assert strip_single_code_fence(plain) == plain


def test_validate_test_command_whitelist_and_injection(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    tests_dir = repo / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_sample.py").write_text("def test_ok(): assert True\n", encoding="utf-8")

    argv = validate_test_command("pytest -q tests/test_sample.py", repo)
    assert argv == ["pytest", "-q", "tests/test_sample.py"]

    for bad_cmd in [
        "bash -c 'echo pwned'",
        "pytest; rm -rf /",
        "pytest && whoami",
        "pytest -o addopts='--eval=1'",
        "pytest -c /tmp/evil.ini",
        "npm test -- --eval 'process.exit(1)'",
        "pytest ../outside.py",
    ]:
        with pytest.raises(SecurityError):
            validate_test_command(bad_cmd, repo)
