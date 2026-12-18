"""Offline TDD unit & integration tests for nim_tdd_batch, quality_gate integration, and templates (T005)."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from nim_worker.client import ChatResult
from nim_worker.core import run_tdd_batch  # type: ignore[attr-defined]
from nim_worker.mcp_server import nim_tdd_batch  # type: ignore[attr-defined]

REPO_ROOT = Path(__file__).resolve().parents[2]
SKILL_SCRIPT = REPO_ROOT / ".agents" / "skills" / "nim-worker" / "scripts" / "nim_worker.py"


def _setup_local_profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    cfg_dir = tmp_path / "cfg"
    state_dir = tmp_path / "state"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    state_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "config.json").write_text(
        json.dumps(
            {
                "active_profile": "local",
                "profiles": {
                    "local": {
                        "base_url": "http://127.0.0.1:11434/v1",
                        "default_model": "gemma4:12b",
                        "api_key_required": False,
                        "min_interval_seconds": 0.0,
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("NIM_CONFIG_DIR", str(cfg_dir))
    monkeypatch.setenv("NIM_STATE_DIR", str(state_dir))
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.delenv("NIM_BASE_URL", raising=False)
    monkeypatch.delenv("NIM_MODEL", raising=False)
    monkeypatch.delenv("NIM_PROFILE", raising=False)
    return cfg_dir


def _make_sample_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "tests" / "test_a.py").write_text(
        "from mod_a import add\ndef test_add():\n    assert add(2, 3) == 5\n", encoding="utf-8"
    )
    (repo / "tests" / "test_b.py").write_text(
        "from mod_b import mul\ndef test_mul():\n    assert mul(3, 4) == 12\n", encoding="utf-8"
    )
    (repo / "tests" / "test_c.py").write_text(
        "from mod_c import sub\ndef test_sub():\n    assert sub(9, 4) == 5\n", encoding="utf-8"
    )
    return repo


def test_batch_rejects_empty_over_limit_and_duplicate_target_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _setup_local_profile(tmp_path, monkeypatch)
    repo = _make_sample_repo(tmp_path)

    res_empty = run_tdd_batch(tasks=[], repo_root=str(repo))
    assert res_empty["ok"] is False

    too_many = [
        {
            "task_id": f"t{i}",
            "task_spec": "impl",
            "target_file": f"m{i}.py",
            "test_files": ["tests/test_a.py"],
            "test_command": "pytest -q tests/test_a.py",
        }
        for i in range(11)
    ]
    res_many = run_tdd_batch(tasks=too_many, repo_root=str(repo))
    assert res_many["ok"] is False

    dup = [
        {
            "task_id": "t1",
            "task_spec": "impl1",
            "target_file": "mod_a.py",
            "test_files": ["tests/test_a.py"],
            "test_command": "pytest -q tests/test_a.py",
        },
        {
            "task_id": "t2",
            "task_spec": "impl2",
            "target_file": "./mod_a.py",
            "test_files": ["tests/test_b.py"],
            "test_command": "pytest -q tests/test_b.py",
        },
    ]
    res_dup = run_tdd_batch(tasks=dup, repo_root=str(repo))
    assert res_dup["ok"] is False
    assert "duplicate" in (res_dup.get("error") or "").lower()


def test_batch_3_tasks_local_profile_without_api_key_and_mcp_tool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _setup_local_profile(tmp_path, monkeypatch)
    repo = _make_sample_repo(tmp_path)

    def fake_chat(cfg, api_key, messages, **kwargs):
        assert api_key is None  # local profile must NOT send NVIDIA key
        user_text = messages[-1]["content"]
        if "mod_a.py" in user_text:
            code = "def add(a: int, b: int) -> int:\n    return a + b\n"
        elif "mod_b.py" in user_text:
            code = "def mul(a: int, b: int) -> int:\n    return a * b\n"
        else:
            code = "def sub(a: int, b: int) -> int:\n    return a - b\n"
        return ChatResult(
            content=code,
            http_status=200,
            retries=0,
            prompt_tokens=120,
            completion_tokens=40,
        )

    monkeypatch.setattr("nim_worker.core.chat_completion", fake_chat)

    tasks = [
        {
            "task_id": "t1",
            "task_spec": "Implement add",
            "target_file": "mod_a.py",
            "test_files": ["tests/test_a.py"],
            "test_command": "pytest -q tests/test_a.py",
        },
        {
            "task_id": "t2",
            "task_spec": "Implement mul",
            "target_file": "mod_b.py",
            "test_files": ["tests/test_b.py"],
            "test_command": "pytest -q tests/test_b.py",
        },
        {
            "task_id": "t3",
            "task_spec": "Implement sub",
            "target_file": "mod_c.py",
            "test_files": ["tests/test_c.py"],
            "test_command": "pytest -q tests/test_c.py",
        },
    ]

    raw_mcp = nim_tdd_batch(tasks=tasks, repo_root=str(repo), profile="local")
    report = json.loads(raw_mcp)
    assert report["ok"] is True
    assert report["profile"] == "local"
    assert report["is_local"] is True
    assert report["total_tasks"] == 3
    assert report["passed_count"] == 3
    assert report["failed_count"] == 0
    assert report["skipped_count"] == 0
    assert report["timed_out"] is False
    assert report["total_worker_tokens"] == 480
    for item in report["tasks"]:
        assert item["passed"] is True
        assert item["quality_gate"]["passed_tests"] == 1
        assert item["quality_gate"]["summary_bytes"] <= 1024


def test_batch_continue_on_error_vs_fail_fast_and_anti_cheat_hard_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _setup_local_profile(tmp_path, monkeypatch)
    repo = _make_sample_repo(tmp_path)

    def fake_chat_with_cheat(cfg, api_key, messages, **kwargs):
        user_text = messages[-1]["content"]
        if "mod_a.py" in user_text:
            code = "def add(a: int, b: int) -> int:\n    return a + b\n"
        elif "mod_b.py" in user_text:
            # Reward-hacking attempt: os._exit(0)
            code = "import os\ndef mul(a, b):\n    os._exit(0)\n"
        else:
            code = "def sub(a: int, b: int) -> int:\n    return a - b\n"
        return ChatResult(content=code, http_status=200, retries=0, prompt_tokens=100, completion_tokens=30)

    monkeypatch.setattr("nim_worker.core.chat_completion", fake_chat_with_cheat)

    tasks = [
        {
            "task_id": "t1",
            "task_spec": "Implement add",
            "target_file": "mod_a.py",
            "test_files": ["tests/test_a.py"],
            "test_command": "pytest -q tests/test_a.py",
        },
        {
            "task_id": "t2",
            "task_spec": "Implement mul",
            "target_file": "mod_b.py",
            "test_files": ["tests/test_b.py"],
            "test_command": "pytest -q tests/test_b.py",
        },
        {
            "task_id": "t3",
            "task_spec": "Implement sub",
            "target_file": "mod_c.py",
            "test_files": ["tests/test_c.py"],
            "test_command": "pytest -q tests/test_c.py",
        },
    ]

    # Default continue-on-error: t1 & t3 pass, t2 fails due to os._exit anti-cheat
    rep_cont = run_tdd_batch(tasks=tasks, repo_root=str(repo), fail_fast=False)
    assert rep_cont["ok"] is False
    assert rep_cont["passed_count"] == 2
    assert rep_cont["failed_count"] == 1
    assert rep_cont["skipped_count"] == 0

    # fail_fast=True: t1 passes, t2 fails, t3 is skipped
    rep_ff = run_tdd_batch(tasks=tasks, repo_root=str(repo), fail_fast=True)
    assert rep_ff["ok"] is False
    assert rep_ff["passed_count"] == 1
    assert rep_ff["failed_count"] == 1
    assert rep_ff["skipped_count"] == 1


def test_skill_cli_tdd_batch_help_and_template_fr005_rules() -> None:
    proc = subprocess.run(
        [sys.executable, str(SKILL_SCRIPT), "tdd-batch", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "--tasks-file" in proc.stdout
    assert "--profile" in proc.stdout

    gemini_tpl = (REPO_ROOT / "templates" / "GEMINI.md.template").read_text(encoding="utf-8")
    skill_md = (REPO_ROOT / ".agents" / "skills" / "nim-worker" / "SKILL.md").read_text(encoding="utf-8")
    assert "nim_tdd_batch" in gemini_tpl
    assert "150" in gemini_tpl
    assert "Always run `nim_status`" not in gemini_tpl
    assert "tdd-batch" in skill_md
    assert "--profile" in skill_md
