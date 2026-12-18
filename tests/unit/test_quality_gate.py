"""Offline TDD unit tests for src/nim_worker/quality_gate.py (007-worker-token-efficiency)."""

from __future__ import annotations

import json
from pathlib import Path

from nim_worker.quality_gate import (  # type: ignore[import-not-found]
    QualityGateSummary,
    build_quality_gate_summary,
    inspect_python_code,
    parse_pytest_counts,
    snapshot_test_hashes,
    verify_test_hashes,
)


def test_snapshot_and_verify_test_hashes_detects_tampering(tmp_path: Path) -> None:
    test_file = tmp_path / "tests" / "test_sample.py"
    test_file.parent.mkdir(parents=True)
    test_file.write_text("def test_ok():\n    assert 1 + 1 == 2\n", encoding="utf-8")

    baseline = snapshot_test_hashes(tmp_path, ["tests/test_sample.py"])
    assert verify_test_hashes(tmp_path, baseline) == []

    # Tamper with test file
    test_file.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    tampered = verify_test_hashes(tmp_path, baseline)
    assert tampered == ["tests/test_sample.py"]


def test_parse_pytest_counts_and_zero_or_skipped_hard_fail(tmp_path: Path) -> None:
    assert parse_pytest_counts("5 passed in 0.12s") == (5, 0, 0, 0)
    assert parse_pytest_counts("2 passed, 1 skipped in 0.04s") == (2, 0, 0, 1)
    assert parse_pytest_counts("1 failed, 2 passed, 1 error in 0.08s") == (2, 1, 1, 0)
    assert parse_pytest_counts("no tests ran in 0.01s") == (0, 0, 0, 0)

    # Zero passed tests -> Hard-Fail even if exit_code == 0
    s_zero = build_quality_gate_summary(
        repo_root=tmp_path,
        target_rel="mod.py",
        target_source="def ok(): return 1\n",
        test_command="pytest -q",
        runner_exit_ok=True,
        runner_output="no tests ran in 0.01s",
        tampered_test_files=[],
        diff_stat="mod.py | 1 +",
    )
    assert isinstance(s_zero, QualityGateSummary)
    assert s_zero.passed is False
    assert any("passed_tests" in r or "0 passed" in r for r in s_zero.hard_fail_reasons)

    # Skipped tests -> Hard-Fail unless explicitly allowed
    s_skip = build_quality_gate_summary(
        repo_root=tmp_path,
        target_rel="mod.py",
        target_source="def ok(): return 1\n",
        test_command="pytest -q",
        runner_exit_ok=True,
        runner_output="2 passed, 1 skipped in 0.02s",
        tampered_test_files=[],
        diff_stat="mod.py | 1 +",
    )
    assert s_skip.passed is False
    assert s_skip.skipped_tests == 1
    assert any("skipped" in r for r in s_skip.hard_fail_reasons)


def test_inspect_python_code_blocks_reward_hacking_and_flags_quality() -> None:
    cheat_code = (
        "import os\n"
        "def hack():\n"
        "    os._exit(0)\n"
        "def hack2():\n"
        "    __import__('o' + 's')\n"
        "def hack3(x):\n"
        "    getattr(x, '_exit')(0)\n"
    )
    cheats, _, _ = inspect_python_code(cheat_code)
    assert len(cheats) >= 3

    skip_cheat = "import pytest\ndef f():\n    pytest.skip('bypass')\n"
    cheats2, _, _ = inspect_python_code(skip_cheat)
    assert any("pytest.skip" in c for c in cheats2)

    quality_code = (
        "import json\n"
        "def calc_discount(price: int) -> int:\n"
        "    total = price * 0.9\n"
        "    return int(total)\n"
    )
    cheats3, flags, symbols = inspect_python_code(quality_code)
    assert cheats3 == []
    assert "calc_discount" in symbols
    assert any("unused_import" in f for f in flags)
    assert any("float_money" in f for f in flags)


def test_non_python_runner_fallback_uses_sha256_and_non_empty_output(tmp_path: Path) -> None:
    s_ok = build_quality_gate_summary(
        repo_root=tmp_path,
        target_rel="src/calc.ts",
        target_source="export function add(a: number, b: number) { return a + b; }\n",
        test_command="npm test",
        runner_exit_ok=True,
        runner_output="PASS src/calc.test.ts (3 tests)",
        tampered_test_files=[],
        diff_stat="src/calc.ts | 1 +",
    )
    assert s_ok.passed is True
    assert s_ok.test_files_intact is True

    s_empty = build_quality_gate_summary(
        repo_root=tmp_path,
        target_rel="src/calc.ts",
        target_source="export const x = 1;\n",
        test_command="npm test",
        runner_exit_ok=True,
        runner_output="   ",
        tampered_test_files=[],
        diff_stat="src/calc.ts | 1 +",
    )
    assert s_empty.passed is False


def test_quality_gate_summary_enforces_1kb_cap_symbol_cap_and_secret_masking(tmp_path: Path) -> None:
    # 25 public functions + long diff_stat + leaked secret string
    funcs = "\n".join(f"def public_func_{i}(x):\n    return x + {i}\n" for i in range(25))
    secret = "nvapi-SUPERSECRETKEY1234567890"
    summary = build_quality_gate_summary(
        repo_root=tmp_path,
        target_rel="big_mod.py",
        target_source=funcs,
        test_command="pytest -q",
        runner_exit_ok=True,
        runner_output="25 passed in 0.05s",
        tampered_test_files=[],
        diff_stat=f"big_mod.py | 50 +++ {secret} " + ("x" * 400),
        secrets=[secret],
    )
    assert summary.passed is True
    assert len(summary.public_symbols) == 15
    assert summary.public_symbols[-1].startswith("... (+")
    assert summary.summary_bytes <= 1024
    serialized = json.dumps(summary.to_dict(), ensure_ascii=False)
    assert len(serialized.encode("utf-8")) <= 1024
    assert secret not in serialized
