"""Integration tests for worker_core.run_tdd_green (TDD Red)."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
import pytest

from nim_worker.core import run_tdd_green
from tests.integration.mock_nim_server import MockNimServer, MockNimState


def _init_git_repo(repo: Path) -> None:
    if shutil.which("git"):
        subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Tester"], cwd=repo, check=True, capture_output=True)


def test_tdd_green_passes_on_second_iteration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)
    (repo / "test_math.py").write_text(
        "from calc import add\ndef test_add():\n    assert add(2, 3) == 5\n",
        encoding="utf-8",
    )
    if shutil.which("git"):
        subprocess.run(["git", "add", "test_math.py"], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)

    def handler(payload: dict, count: int):
        code = "def add(a, b):\n    return a - b\n" if count == 1 else "```python\ndef add(a, b):\n    return a + b\n```\n"
        return 200, {}, {"choices": [{"message": {"content": code}}], "usage": {"prompt_tokens": 15, "completion_tokens": 8}}

    pytest_bin = str(Path(sys.executable).parent / "pytest")
    # Ensure standard 'pytest' is on PATH for whitelisted command execution.
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}:{Path('/usr/bin')}:{Path('/bin')}")
    assert Path(pytest_bin).exists()

    state = MockNimState(chat_handler=handler)
    with MockNimServer(state) as srv:
        monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-tdd-key")
        monkeypatch.setenv("NIM_CONFIG_DIR", str(tmp_path / "cfg"))
        monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "state"))
        monkeypatch.setenv("NIM_BASE_URL", srv.base_url)
        monkeypatch.setenv("NIM_MODEL", "z-ai/glm-5.3-flash")
        monkeypatch.setenv("NIM_MIN_INTERVAL_SECONDS", "0")

        res = run_tdd_green(
            task_spec="Implement add(a, b)",
            test_files=["test_math.py"],
            target_file="calc.py",
            test_command="pytest -q test_math.py",
            repo_root=str(repo),
            interface="core",
        )
        assert res["ok"] is True, res
        assert res["passed"] is True, res
        assert res["iterations"] == 2
        assert res["prompt_tokens"] == 30
        assert res["completion_tokens"] == 16
        assert "new file: calc.py" in res["diff_stat"]
        assert res["last_error_tail"] is None


def test_tdd_green_fails_after_3_iterations_with_tail(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "test_fail.py").write_text(
        "from calc import add\ndef test_add():\n    assert add(2, 3) == 5\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}:{Path('/usr/bin')}:{Path('/bin')}")

    state = MockNimState(
        chat_handler=lambda p, c: (
            200,
            {},
            {"choices": [{"message": {"content": "def add(a, b):\n    return 0\n"}}], "usage": {"prompt_tokens": 5, "completion_tokens": 5}},
        )
    )
    with MockNimServer(state) as srv:
        monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-tdd-key")
        monkeypatch.setenv("NIM_CONFIG_DIR", str(tmp_path / "cfg"))
        monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "state"))
        monkeypatch.setenv("NIM_BASE_URL", srv.base_url)
        monkeypatch.setenv("NIM_MODEL", "z-ai/glm-5.3-flash")
        monkeypatch.setenv("NIM_MIN_INTERVAL_SECONDS", "0")

        res = run_tdd_green(
            task_spec="Implement add(a, b)",
            test_files=["test_fail.py"],
            target_file="calc.py",
            test_command="pytest -q test_fail.py",
            repo_root=str(repo),
            interface="core",
        )
        assert res["ok"] is True
        assert res["passed"] is False
        assert res["iterations"] == 3
        assert res["last_error_tail"] is not None
        assert len(res["last_error_tail"]) > 0


def test_tdd_green_pytest_imports_root_module_from_tests_subdir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "tests" / "test_sub.py").write_text(
        "from root_mod import double\ndef test_double():\n    assert double(4) == 8\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}:{Path('/usr/bin')}:{Path('/bin')}")

    state = MockNimState(
        chat_handler=lambda p, c: (
            200,
            {},
            {"choices": [{"message": {"content": "def double(x: int) -> int:\n    return x * 2\n"}}]},
        )
    )
    with MockNimServer(state) as srv:
        monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-tdd-key")
        monkeypatch.setenv("NIM_CONFIG_DIR", str(tmp_path / "cfg"))
        monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "state"))
        monkeypatch.setenv("NIM_BASE_URL", srv.base_url)
        monkeypatch.setenv("NIM_MODEL", "qwen/qwen4-35b-a3b")
        monkeypatch.setenv("NIM_MIN_INTERVAL_SECONDS", "0")

        res = run_tdd_green(
            task_spec="Implement double(x: int) -> int",
            test_files=["tests/test_sub.py"],
            target_file="root_mod.py",
            test_command="pytest -q tests/test_sub.py",
            repo_root=str(repo),
            interface="core",
        )
        assert res["ok"] is True
        assert res["passed"] is True, res


def test_tdd_green_context_files_max_tokens_and_enable_thinking_mapping(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "domain.py").write_text("RATE = 10\n", encoding="utf-8")
    (repo / ".env.secret").write_text("SECRET=1\n", encoding="utf-8")
    (repo / "tests" / "test_calc.py").write_text(
        "from calc import compute\ndef test_compute():\n    assert compute(3) == 30\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}:{Path('/usr/bin')}:{Path('/bin')}")

    state = MockNimState(
        chat_handler=lambda p, c: (
            200,
            {},
            {"choices": [{"message": {"content": "def compute(n: int) -> int:\n    return n * 10\n"}}]},
        )
    )
    with MockNimServer(state) as srv:
        monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-tdd-key")
        monkeypatch.setenv("NIM_CONFIG_DIR", str(tmp_path / "cfg"))
        monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "state"))
        monkeypatch.setenv("NIM_BASE_URL", srv.base_url)
        monkeypatch.setenv("NIM_MODEL", "qwen/qwen4-35b-a3b")
        monkeypatch.setenv("NIM_MIN_INTERVAL_SECONDS", "0")

        # Sensitive context_file is blocked before any remote call
        blk = run_tdd_green(
            task_spec="x",
            test_files=["tests/test_calc.py"],
            target_file="calc.py",
            test_command="pytest -q tests/test_calc.py",
            repo_root=str(repo),
            context_files=[".env.secret"],
        )
        assert blk["ok"] is False
        assert len(state.requests) == 0

        res = run_tdd_green(
            task_spec="Implement compute",
            test_files=["tests/test_calc.py"],
            target_file="calc.py",
            test_command="pytest -q tests/test_calc.py",
            repo_root=str(repo),
            context_files=["domain.py"],
            max_tokens=8192,
            reasoning_effort="none",
        )
        assert res["ok"] is True
        assert res["passed"] is True, res
        assert "reasoning_fallback" in res
        req = state.requests[0]
        assert req["max_tokens"] == 8192
        assert req["chat_template_kwargs"] == {"enable_thinking": False}
        assert "RATE = 10" in req["messages"][1]["content"]

