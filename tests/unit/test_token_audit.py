"""Offline TDD unit tests for scripts/token_audit.py (006-token-savings-eval)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts" / "token_audit.py"
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))


def _import_token_audit():
    import token_audit  # type: ignore[import-not-found]

    return token_audit


def test_estimate_tokens_deterministic_and_positive() -> None:
    mod = _import_token_audit()
    assert mod.estimate_tokens("") == 0
    assert mod.estimate_tokens("def add(a, b): return a + b") >= 1
    assert mod.estimate_tokens("x" * 350) == 100


def test_benchmark_task_tier_constraints() -> None:
    mod = _import_token_audit()
    tier = mod.BenchmarkTaskTier(
        tier="small",
        spec_tokens=120,
        context_tokens=0,
        test_tokens=200,
        code_tokens=180,
        error_tail_tokens=90,
    )
    assert tier.tier == "small"

    with pytest.raises(ValueError):
        mod.BenchmarkTaskTier(
            tier="invalid",  # type: ignore[arg-type]
            spec_tokens=10,
            context_tokens=0,
            test_tokens=10,
            code_tokens=10,
            error_tail_tokens=0,
        )

    with pytest.raises(ValueError):
        mod.BenchmarkTaskTier(
            tier="small",
            spec_tokens=0,
            context_tokens=0,
            test_tokens=10,
            code_tokens=10,
            error_tail_tokens=0,
        )


def test_simulate_arms_pass_1_small_vs_large_break_even() -> None:
    mod = _import_token_audit()

    small_task = mod.BenchmarkTaskTier(
        tier="small",
        spec_tokens=100,
        context_tokens=0,
        test_tokens=150,
        code_tokens=140,
        error_tail_tokens=80,
    )
    small_arms = mod.simulate_arms(small_task, iterations=1)
    assert set(small_arms.keys()) == {
        "frontier_only",
        "frontier_plus_worker",
        "worker_plus_reread",
        "worker_fail_escalation",
    }
    a_small = small_arms["frontier_only"]
    b_small = small_arms["frontier_plus_worker"]
    assert a_small.worker_total_tokens == 0
    assert a_small.schema_overhead_tokens == 0
    assert b_small.schema_overhead_tokens == 350 * b_small.turns
    assert b_small.worker_total_tokens > 0
    # Output tokens should still be smaller for worker arm, even on small tasks
    assert b_small.frontier_output_tokens < a_small.frontier_output_tokens

    large_task = mod.BenchmarkTaskTier(
        tier="large_context",
        spec_tokens=220,
        context_tokens=3200,
        test_tokens=600,
        code_tokens=1400,
        error_tail_tokens=250,
    )
    large_arms = mod.simulate_arms(large_task, iterations=1)
    cmp_large = mod.compare_savings(
        large_arms["frontier_only"],
        large_arms["frontier_plus_worker"],
        tier="large_context",
        scenario="pass_1",
    )
    assert cmp_large.break_even_reached is True
    assert cmp_large.total_savings_pct > 0.0
    assert cmp_large.output_savings_pct > 50.0
    assert cmp_large.weighted_cost_savings_pct > cmp_large.total_savings_pct


def test_simulate_arms_multi_turn_fix_escalation_and_reread() -> None:
    mod = _import_token_audit()
    long_task = mod.BenchmarkTaskTier(
        tier="long_code",
        spec_tokens=200,
        context_tokens=300,
        test_tokens=500,
        code_tokens=1800,
        error_tail_tokens=200,
    )
    arms_iter1 = mod.simulate_arms(long_task, iterations=1)
    arms_iter2 = mod.simulate_arms(long_task, iterations=2)

    # Quadratic context growth on frontier_only when fixing errors in turn 2
    assert (
        arms_iter2["frontier_only"].frontier_total_tokens
        > arms_iter1["frontier_only"].frontier_total_tokens * 1.8
    )
    # Worker isolates retry inside NIM worker: frontier tokens remain constant across worker retries
    assert (
        arms_iter2["frontier_plus_worker"].frontier_total_tokens
        == arms_iter1["frontier_plus_worker"].frontier_total_tokens
    )
    assert (
        arms_iter2["frontier_plus_worker"].worker_total_tokens
        > arms_iter1["frontier_plus_worker"].worker_total_tokens
    )

    # Re-read anti-pattern adds generated code tokens back to frontier input
    reread = arms_iter1["worker_plus_reread"]
    worker = arms_iter1["frontier_plus_worker"]
    assert reread.frontier_input_tokens > worker.frontier_input_tokens

    # Escalation after 3 worker failures costs more than clean delegation
    esc = arms_iter1["worker_fail_escalation"]
    assert esc.frontier_total_tokens > worker.frontier_total_tokens
    cmp_esc = mod.compare_savings(
        arms_iter1["frontier_only"],
        esc,
        tier="long_code",
        scenario="fail_3_escalation",
    )
    assert cmp_esc.total_savings_pct < 0.0
    assert cmp_esc.break_even_reached is False


def test_cli_case04_dir_outputs_12_scenario_rows(tmp_path: Path) -> None:
    # Build synthetic case-04 directory structure
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir(parents=True)
    (tmp_path / "task_lru.py").write_text("class LRUCache:\n    pass\n" * 15, encoding="utf-8")
    (tests_dir / "test_lru.py").write_text("def test_lru():\n    assert True\n" * 15, encoding="utf-8")

    (tmp_path / "order_engine.py").write_text("class OrderWorkflowEngine:\n    pass\n" * 120, encoding="utf-8")
    (tests_dir / "test_order_engine.py").write_text("def test_order():\n    assert True\n" * 40, encoding="utf-8")

    (tmp_path / "billing_service.py").write_text("class BillingService:\n    pass\n" * 90, encoding="utf-8")
    (tests_dir / "test_billing.py").write_text("def test_billing():\n    assert True\n" * 30, encoding="utf-8")
    for idx in range(1, 5):
        (tmp_path / f"ctx_0{idx}_mod.py").write_text(f"# context {idx}\n" * 150, encoding="utf-8")

    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--case04-dir", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    payload = json.loads(proc.stdout)
    assert "tiers" in payload
    assert "comparisons" in payload
    assert len(payload["comparisons"]) == 12
    tiers = {row["tier"] for row in payload["comparisons"]}
    scenarios = {row["scenario"] for row in payload["comparisons"]}
    assert tiers == {"small", "long_code", "large_context"}
    assert scenarios == {"pass_1", "pass_2_fix", "fail_3_escalation", "reread_antipattern"}
    for row in payload["comparisons"]:
        assert "weighted_cost_savings_pct" in row
        assert "cached_input_cost_savings_pct" in row
        assert "break_even_reached" in row


def test_long_context_100k_batch_and_cache_ttl_expiry(tmp_path: Path) -> None:
    mod = _import_token_audit()

    # 100k+ context + 5 medium/long tasks (600 output tok each = 3,000 total output tok)
    cmp_ok = mod.simulate_long_context_batch(
        context_tokens=120000,
        batch_size=5,
        per_task_output_tokens=600,
        cached_input_discount=0.8,
        output_cost_multiplier=4.0,
        cache_ttl_expired=False,
    )
    assert cmp_ok.context_tokens == 120000
    assert cmp_ok.batch_size == 5
    assert cmp_ok.savings_vs_solo_per_task_pct >= 60.0
    assert cmp_ok.savings_vs_solo_batched_pct >= 20.0
    assert cmp_ok.break_even_total_output_tokens >= 1

    # 5-min Prompt Cache TTL expiration penalty must sharply degrade or invert savings vs solo batched
    cmp_expired = mod.simulate_long_context_batch(
        context_tokens=120000,
        batch_size=5,
        per_task_output_tokens=600,
        cached_input_discount=0.8,
        output_cost_multiplier=4.0,
        cache_ttl_expired=True,
    )
    assert cmp_expired.worker_batched_weighted_cost > cmp_ok.worker_batched_weighted_cost
    assert cmp_expired.savings_vs_solo_batched_pct < 0.0

    # CLI --long-context-batch --markdown-out classroom report generation
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir(parents=True)
    (tmp_path / "task_lru.py").write_text("class LRUCache:\n    pass\n" * 15, encoding="utf-8")
    (tests_dir / "test_lru.py").write_text("def test_lru():\n    assert True\n" * 15, encoding="utf-8")
    (tmp_path / "order_engine.py").write_text("class OrderWorkflowEngine:\n    pass\n" * 120, encoding="utf-8")
    (tests_dir / "test_order_engine.py").write_text("def test_order():\n    assert True\n" * 40, encoding="utf-8")
    (tmp_path / "billing_service.py").write_text("class BillingService:\n    pass\n" * 90, encoding="utf-8")
    (tests_dir / "test_billing.py").write_text("def test_billing():\n    assert True\n" * 30, encoding="utf-8")
    for idx in range(1, 5):
        (tmp_path / f"ctx_0{idx}_mod.py").write_text(f"# context {idx}\n" * 150, encoding="utf-8")

    md_out = tmp_path / "classroom_report.md"
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_PATH),
            "--case04-dir",
            str(tmp_path),
            "--long-context-batch",
            "--markdown-out",
            str(md_out),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert md_out.is_file()
    md_text = md_out.read_text(encoding="utf-8")
    assert "100k+" in md_text or "120,000" in md_text
    assert "TTL" in md_text
    assert "private_lan" in md_text or "local" in md_text

