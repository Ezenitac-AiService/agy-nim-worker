"""Offline integrity and TDD Red verification for benchmarks/case-08-rag-toolkit-ab."""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_DIR = REPO_ROOT / "benchmarks" / "case-08-rag-toolkit-ab"
MODULES = ["chunker", "bm25_index", "log_sanitizer", "eval_metrics"]
REQUIRED_TASK_KEYS = {"task_spec", "test_files", "target_file", "test_command"}


def test_fixture_files_exist() -> None:
    for rel in [
        "BENCHMARK_SPEC.md",
        "tasks_nim.json",
        "tasks_groq.json",
        "run_benchmark.py",
    ]:
        assert (FIXTURE_DIR / rel).exists(), f"Missing fixture file: {rel}"
    for mod in MODULES:
        assert (FIXTURE_DIR / "stubs" / f"{mod}.py").exists(), f"Missing stub: {mod}.py"
        assert (FIXTURE_DIR / "tests" / f"test_{mod}.py").exists(), f"Missing test: test_{mod}.py"


def test_stubs_have_no_cross_module_imports() -> None:
    module_set = set(MODULES)
    for mod in MODULES:
        path = FIXTURE_DIR / "stubs" / f"{mod}.py"
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in module_set
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in module_set


def test_task_batch_json_schema_matches_run_tdd_batch() -> None:
    for name in ("tasks_nim.json", "tasks_groq.json"):
        data = json.loads((FIXTURE_DIR / name).read_text(encoding="utf-8"))
        assert isinstance(data, dict)
        assert data.get("batch_timeout_seconds") == 180.0
        tasks = data.get("tasks")
        assert isinstance(tasks, list) and len(tasks) == 4
        targets = set()
        for task in tasks:
            missing = REQUIRED_TASK_KEYS - set(task.keys())
            assert not missing, f"{name} task missing keys: {missing}"
            assert isinstance(task["test_files"], list) and len(task["test_files"]) == 1
            targets.add(task["target_file"])
        assert targets == {f"{m}.py" for m in MODULES}


def test_all_four_frozen_tests_initially_fail_against_stubs() -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(FIXTURE_DIR / "stubs")
    for mod in MODULES:
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "-c",
                "/dev/null",
                "-p",
                "no:cacheprovider",
                str(FIXTURE_DIR / "tests" / f"test_{mod}.py"),
            ],
            cwd=FIXTURE_DIR,
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert proc.returncode != 0, f"Expected initial Red for {mod}, got exit 0"


def test_run_benchmark_dry_run_exits_zero_without_network() -> None:
    proc = subprocess.run(
        [sys.executable, str(FIXTURE_DIR / "run_benchmark.py"), "--dry-run"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert proc.returncode == 0, f"dry-run failed: {proc.stderr}"
    payload = json.loads(proc.stdout)
    assert payload["mode"] == "dry-run"
    assert payload["network_calls"] == 0
    assert [arm["arm"] for arm in payload["arms"]] == [
        "arm_a_solo",
        "arm_b_nim",
        "arm_b_groq",
    ]


def test_fixture_hygiene_no_personal_paths_or_secrets() -> None:
    for path in sorted(FIXTURE_DIR.rglob("*")):
        if not path.is_file() or path.suffix not in {".py", ".md", ".json"}:
            continue
        text = path.read_text(encoding="utf-8")
        for needle in ("/Users/dev/", "nvapi-", "gsk_", "192.168.0.175"):
            assert needle not in text, f"Leaked {needle!r} in {path}"


def test_run_benchmark_worker_usage_summary_and_fallback() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "case08_run_benchmark", FIXTURE_DIR / "run_benchmark.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    summary = mod._summarize_worker_usage(
        [
            json.dumps({"retries": 1, "prompt_tokens": 100, "completion_tokens": 50, "duration_ms": 1200}),
            "{malformed json",
            json.dumps({"retries": 0, "prompt_tokens": 200, "completion_tokens": 80, "duration_ms": 800}),
            "",
        ]
    )
    assert summary == {
        "calls": 2,
        "retries": 1,
        "prompt_tokens": 300,
        "completion_tokens": 130,
        "duration_ms": 2000,
    }
    assert mod._read_usage_lines(FIXTURE_DIR / "does-not-exist.jsonl") == []
    sanitized = mod._sanitize_response_tail(f"ok {Path.home()}/repo")
    assert str(Path.home()) not in sanitized
    assert "~/repo" in sanitized
