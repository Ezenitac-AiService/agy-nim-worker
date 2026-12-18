"""Integration tests for reusable templates and Git pre-commit hook blocking (TDD Red)."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

TEMPLATES_DIR = Path("/Users/dev/DEV/agy-nim-worker/templates")


def test_templates_exist_with_required_clauses() -> None:
    gemini = TEMPLATES_DIR / "GEMINI.md.template"
    const = TEMPLATES_DIR / "constitution-tdd.md.template"
    hook = TEMPLATES_DIR / "pre-commit.template"

    assert gemini.exists()
    assert const.exists()
    assert hook.exists()

    gemini_text = gemini.read_text(encoding="utf-8")
    assert "nim_status" in gemini_text
    assert "nim_tdd_green" in gemini_text
    assert "git diff" in gemini_text

    const_text = const.read_text(encoding="utf-8")
    assert "[TEST]" in const_text
    assert "[IMPL]" in const_text


def test_pre_commit_hook_blocks_failing_test_and_allows_passing_test(tmp_path: Path) -> None:
    if not shutil.which("git"):
        pytest.skip("git not installed")

    hook_src = TEMPLATES_DIR / "pre-commit.template"
    assert hook_src.exists()

    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Tester"], cwd=repo, check=True, capture_output=True)

    hook_dst = repo / ".git" / "hooks" / "pre-commit"
    hook_dst.write_text(hook_src.read_text(encoding="utf-8"), encoding="utf-8")
    os.chmod(hook_dst, 0o755)

    test_file = repo / "test_sample.py"
    test_file.write_text("def test_fail():\n    assert False\n", encoding="utf-8")
    subprocess.run(["git", "add", "test_sample.py"], cwd=repo, check=True, capture_output=True)

    env = os.environ.copy()
    env["NIM_PRECOMMIT_TEST_CMD"] = f"{sys.executable} -m pytest -q"

    fail_commit = subprocess.run(
        ["git", "commit", "-m", "should fail"],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
    )
    assert fail_commit.returncode != 0

    test_file.write_text("def test_pass():\n    assert True\n", encoding="utf-8")
    subprocess.run(["git", "add", "test_sample.py"], cwd=repo, check=True, capture_output=True)
    pass_commit = subprocess.run(
        ["git", "commit", "-m", "should pass"],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
    )
    assert pass_commit.returncode == 0
