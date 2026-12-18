#!/usr/bin/env python3
"""Deterministic A/B token & break-even analyzer for Frontier vs Frontier+Worker (006-token-savings-eval)."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

TierName = Literal["small", "long_code", "large_context"]
ArmName = Literal[
    "frontier_only",
    "frontier_plus_worker",
    "worker_plus_reread",
    "worker_fail_escalation",
]
ScenarioName = Literal[
    "pass_1",
    "pass_2_fix",
    "fail_3_escalation",
    "reread_antipattern",
]

VALID_TIERS = {"small", "long_code", "large_context"}
VALID_ARMS = {
    "frontier_only",
    "frontier_plus_worker",
    "worker_plus_reread",
    "worker_fail_escalation",
}
VALID_SCENARIOS = {
    "pass_1",
    "pass_2_fix",
    "fail_3_escalation",
    "reread_antipattern",
}


@dataclass(frozen=True)
class BenchmarkTaskTier:
    """Task complexity tier measurements (data-model.md §1)."""

    tier: TierName
    spec_tokens: int
    context_tokens: int
    test_tokens: int
    code_tokens: int
    error_tail_tokens: int

    def __post_init__(self) -> None:
        if self.tier not in VALID_TIERS:
            raise ValueError(f"Invalid tier: {self.tier!r}")
        if self.spec_tokens < 1:
            raise ValueError("spec_tokens must be >= 1")
        if self.context_tokens < 0:
            raise ValueError("context_tokens must be >= 0")
        if self.test_tokens < 1:
            raise ValueError("test_tokens must be >= 1")
        if self.code_tokens < 1:
            raise ValueError("code_tokens must be >= 1")
        if self.error_tail_tokens < 0:
            raise ValueError("error_tail_tokens must be >= 0")


@dataclass(frozen=True)
class ArmTokenMetrics:
    """Cumulative token metrics for a single execution arm (data-model.md §2)."""

    arm: ArmName
    turns: int
    schema_overhead_tokens: int
    frontier_input_tokens: int
    frontier_output_tokens: int
    frontier_total_tokens: int
    worker_total_tokens: int

    def __post_init__(self) -> None:
        if self.arm not in VALID_ARMS:
            raise ValueError(f"Invalid arm: {self.arm!r}")
        if self.turns < 1:
            raise ValueError("turns must be >= 1")
        if self.schema_overhead_tokens < 0:
            raise ValueError("schema_overhead_tokens must be >= 0")


@dataclass(frozen=True)
class SavingsComparison:
    """Arm A vs Arm B token & cost savings comparison (data-model.md §3)."""

    tier: str
    scenario: ScenarioName
    input_savings_pct: float
    output_savings_pct: float
    total_savings_pct: float
    weighted_cost_savings_pct: float
    cached_input_cost_savings_pct: float
    break_even_reached: bool
    verdict: str


def estimate_tokens(text: str) -> int:
    """Deterministic code-aware token estimator (~3.5 chars/token, zero external deps)."""
    if not text:
        return 0
    return max(1, round(len(text) / 3.5))


def _worker_tokens_for_iterations(task: BenchmarkTaskTier, iterations: int) -> int:
    """Compute cumulative NIM worker tokens across internal TDD retry iterations."""
    total = 0
    base_worker_sys = 450
    for idx in range(iterations):
        retry_context = idx * (task.code_tokens + task.error_tail_tokens)
        prompt_tok = (
            base_worker_sys
            + task.spec_tokens
            + task.context_tokens
            + task.test_tokens
            + retry_context
        )
        completion_tok = task.code_tokens + 60
        total += prompt_tok + completion_tok
    return total


def simulate_arms(
    task: BenchmarkTaskTier,
    iterations: int = 1,
    schema_overhead_per_turn: int = 350,
    base_system_tokens: int = 1500,
) -> dict[str, ArmTokenMetrics]:
    """Simulate frontier and worker cumulative token usage across 4 execution arms."""
    if iterations < 1:
        raise ValueError("iterations must be >= 1")

    # 1. Arm A: frontier_only (writes code directly + runs pytest; retries accumulate in context)
    a_in_total = 0
    a_out_total = 0
    running_ctx = base_system_tokens + task.spec_tokens + task.context_tokens + task.test_tokens
    for idx in range(iterations):
        a_in_total += running_ctx
        turn_out = task.code_tokens + 80
        a_out_total += turn_out
        if idx < iterations - 1:
            running_ctx += turn_out + task.error_tail_tokens
        else:
            running_ctx += turn_out + 60  # pytest pass summary
    # Final frontier confirmation turn after tests pass
    a_in_total += running_ctx
    a_out_total += 60
    a_turns = iterations + 1
    frontier_only = ArmTokenMetrics(
        arm="frontier_only",
        turns=a_turns,
        schema_overhead_tokens=0,
        frontier_input_tokens=a_in_total,
        frontier_output_tokens=a_out_total,
        frontier_total_tokens=a_in_total + a_out_total,
        worker_total_tokens=0,
    )

    # 2. Arm B: frontier_plus_worker (compact MCP call + compact diff_stat return; retries isolated)
    b_call_out = 65
    b_reply_out = 45
    b_diff_stat_in = 120
    b_in_1 = base_system_tokens + schema_overhead_per_turn + task.spec_tokens
    b_in_2 = b_in_1 + b_call_out + b_diff_stat_in
    b_in_total = b_in_1 + b_in_2
    b_out_total = b_call_out + b_reply_out
    b_turns = 2
    frontier_plus_worker = ArmTokenMetrics(
        arm="frontier_plus_worker",
        turns=b_turns,
        schema_overhead_tokens=schema_overhead_per_turn * b_turns,
        frontier_input_tokens=b_in_total,
        frontier_output_tokens=b_out_total,
        frontier_total_tokens=b_in_total + b_out_total,
        worker_total_tokens=_worker_tokens_for_iterations(task, iterations),
    )

    # 3. Anti-pattern: worker_plus_reread (Frontier calls read_file on generated code after worker succeeds)
    r_turns = 3
    r_read_call_out = 30
    r_in_3 = b_in_2 + r_read_call_out + task.code_tokens + 40
    r_in_total = b_in_1 + b_in_2 + r_in_3
    r_out_total = b_call_out + r_read_call_out + 60
    worker_plus_reread = ArmTokenMetrics(
        arm="worker_plus_reread",
        turns=r_turns,
        schema_overhead_tokens=schema_overhead_per_turn * r_turns,
        frontier_input_tokens=r_in_total,
        frontier_output_tokens=r_out_total,
        frontier_total_tokens=r_in_total + r_out_total,
        worker_total_tokens=_worker_tokens_for_iterations(task, iterations),
    )

    # 4. Worst-case: worker_fail_escalation (Worker fails 3x -> Frontier reads code/tests/context and fixes)
    e_turns = 3
    e_fail_resp_in = 150 + task.error_tail_tokens
    e_in_1 = b_in_1
    e_out_1 = b_call_out
    e_in_2 = (
        e_in_1
        + e_out_1
        + e_fail_resp_in
        + task.context_tokens
        + task.test_tokens
        + task.code_tokens
    )
    e_out_2 = task.code_tokens + 80
    e_in_3 = e_in_2 + e_out_2 + 60
    e_out_3 = 60
    e_in_total = e_in_1 + e_in_2 + e_in_3
    e_out_total = e_out_1 + e_out_2 + e_out_3
    worker_fail_escalation = ArmTokenMetrics(
        arm="worker_fail_escalation",
        turns=e_turns,
        schema_overhead_tokens=schema_overhead_per_turn * e_turns,
        frontier_input_tokens=e_in_total,
        frontier_output_tokens=e_out_total,
        frontier_total_tokens=e_in_total + e_out_total,
        worker_total_tokens=_worker_tokens_for_iterations(task, 3),
    )

    return {
        "frontier_only": frontier_only,
        "frontier_plus_worker": frontier_plus_worker,
        "worker_plus_reread": worker_plus_reread,
        "worker_fail_escalation": worker_fail_escalation,
    }


def _pct_savings(baseline: float, candidate: float) -> float:
    if baseline <= 0:
        return 0.0
    return round(((baseline - candidate) / baseline) * 100.0, 2)


def compare_savings(
    a: ArmTokenMetrics,
    b: ArmTokenMetrics,
    tier: str,
    scenario: ScenarioName,
    output_cost_multiplier: float = 4.0,
    cached_input_discount: float = 0.8,
) -> SavingsComparison:
    """Compare Arm A (frontier_only) against Arm B candidate across token & cost metrics."""
    if scenario not in VALID_SCENARIOS:
        raise ValueError(f"Invalid scenario: {scenario!r}")

    input_pct = _pct_savings(a.frontier_input_tokens, b.frontier_input_tokens)
    output_pct = _pct_savings(a.frontier_output_tokens, b.frontier_output_tokens)
    total_pct = _pct_savings(a.frontier_total_tokens, b.frontier_total_tokens)

    a_weighted = a.frontier_input_tokens + output_cost_multiplier * a.frontier_output_tokens
    b_weighted = b.frontier_input_tokens + output_cost_multiplier * b.frontier_output_tokens
    weighted_pct = _pct_savings(a_weighted, b_weighted)

    # Prompt Caching sensitivity: assume cached_input_discount (e.g. 80%) applies to repeated input
    effective_in_weight = 1.0 - cached_input_discount
    a_cached = (
        a.frontier_input_tokens * effective_in_weight
        + output_cost_multiplier * a.frontier_output_tokens
    )
    b_cached = (
        b.frontier_input_tokens * effective_in_weight
        + output_cost_multiplier * b.frontier_output_tokens
    )
    cached_pct = _pct_savings(a_cached, b_cached)

    break_even = total_pct > 0.0
    if total_pct >= 35.0:
        verdict = "STRONGLY_FAVOR_WORKER"
    elif total_pct > 0.0:
        verdict = "FAVOR_WORKER"
    elif weighted_pct > 0.0:
        verdict = "MARGINAL_COST_WIN_ONLY"
    else:
        verdict = "FAVOR_FRONTIER_ONLY"

    return SavingsComparison(
        tier=tier,
        scenario=scenario,
        input_savings_pct=input_pct,
        output_savings_pct=output_pct,
        total_savings_pct=total_pct,
        weighted_cost_savings_pct=weighted_pct,
        cached_input_cost_savings_pct=cached_pct,
        break_even_reached=break_even,
        verdict=verdict,
    )


def _read_text_if_exists(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


def load_case04_tiers(case04_dir: Path) -> list[BenchmarkTaskTier]:
    """Derive 3 real BenchmarkTaskTier profiles from case-04 generated artifacts."""
    tests_dir = case04_dir / "tests"

    small_code = _read_text_if_exists(case04_dir / "task_lru.py")
    small_test = _read_text_if_exists(tests_dir / "test_lru.py")

    long_code = _read_text_if_exists(case04_dir / "order_engine.py")
    long_test = _read_text_if_exists(tests_dir / "test_order_engine.py")

    large_code = _read_text_if_exists(case04_dir / "billing_service.py")
    large_test = _read_text_if_exists(tests_dir / "test_billing.py")
    ctx_files = sorted(case04_dir.glob("ctx_0*.py"))
    large_ctx = "\n".join(_read_text_if_exists(p) for p in ctx_files)

    if not small_code or not long_code or not large_code:
        raise FileNotFoundError(
            f"Expected task_lru.py, order_engine.py, billing_service.py inside {case04_dir}"
        )

    return [
        BenchmarkTaskTier(
            tier="small",
            spec_tokens=90,
            context_tokens=0,
            test_tokens=max(1, estimate_tokens(small_test)),
            code_tokens=max(1, estimate_tokens(small_code)),
            error_tail_tokens=120,
        ),
        BenchmarkTaskTier(
            tier="long_code",
            spec_tokens=220,
            context_tokens=0,
            test_tokens=max(1, estimate_tokens(long_test)),
            code_tokens=max(1, estimate_tokens(long_code)),
            error_tail_tokens=260,
        ),
        BenchmarkTaskTier(
            tier="large_context",
            spec_tokens=240,
            context_tokens=estimate_tokens(large_ctx),
            test_tokens=max(1, estimate_tokens(large_test)),
            code_tokens=max(1, estimate_tokens(large_code)),
            error_tail_tokens=260,
        ),
    ]


def run_case04_audit(
    case04_dir: Path,
    schema_overhead_per_turn: int = 350,
    base_system_tokens: int = 1500,
) -> dict[str, object]:
    """Run full 3-tier x 4-scenario deterministic audit on a case-04 directory."""
    tiers = load_case04_tiers(case04_dir)
    comparisons: list[dict[str, object]] = []
    arm_details: dict[str, dict[str, object]] = {}

    for tier in tiers:
        arms_1 = simulate_arms(
            tier,
            iterations=1,
            schema_overhead_per_turn=schema_overhead_per_turn,
            base_system_tokens=base_system_tokens,
        )
        arms_2 = simulate_arms(
            tier,
            iterations=2,
            schema_overhead_per_turn=schema_overhead_per_turn,
            base_system_tokens=base_system_tokens,
        )
        arm_details[tier.tier] = {
            "pass_1": {k: asdict(v) for k, v in arms_1.items()},
            "pass_2_fix": {k: asdict(v) for k, v in arms_2.items()},
        }

        pairs: list[tuple[ScenarioName, ArmTokenMetrics, ArmTokenMetrics]] = [
            ("pass_1", arms_1["frontier_only"], arms_1["frontier_plus_worker"]),
            ("pass_2_fix", arms_2["frontier_only"], arms_2["frontier_plus_worker"]),
            ("reread_antipattern", arms_1["frontier_only"], arms_1["worker_plus_reread"]),
            ("fail_3_escalation", arms_1["frontier_only"], arms_1["worker_fail_escalation"]),
        ]
        for scenario, arm_a, arm_b in pairs:
            cmp_row = compare_savings(arm_a, arm_b, tier=tier.tier, scenario=scenario)
            row_dict = asdict(cmp_row)
            row_dict["arm_a_total_tokens"] = arm_a.frontier_total_tokens
            row_dict["arm_b_total_tokens"] = arm_b.frontier_total_tokens
            row_dict["arm_a_output_tokens"] = arm_a.frontier_output_tokens
            row_dict["arm_b_output_tokens"] = arm_b.frontier_output_tokens
            row_dict["worker_total_tokens"] = arm_b.worker_total_tokens
            comparisons.append(row_dict)

    return {
        "parameters": {
            "schema_overhead_per_turn": schema_overhead_per_turn,
            "base_system_tokens": base_system_tokens,
            "output_cost_multiplier": 4.0,
            "cached_input_discount": 0.8,
        },
        "tiers": [asdict(t) for t in tiers],
        "comparisons": comparisons,
        "arms": arm_details,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic Frontier vs Frontier+Worker token savings auditor."
    )
    parser.add_argument(
        "--case04-dir",
        type=Path,
        required=True,
        help="Path to case-04 generated artifacts directory.",
    )
    parser.add_argument(
        "--schema-overhead",
        type=int,
        default=350,
        help="MCP tool schema token overhead per frontier turn (default: 350).",
    )
    parser.add_argument(
        "--base-system-tokens",
        type=int,
        default=1500,
        help="Baseline frontier system prompt tokens (default: 1500).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path to write JSON report.",
    )
    args = parser.parse_args(argv)

    result = run_case04_audit(
        args.case04_dir,
        schema_overhead_per_turn=args.schema_overhead,
        base_system_tokens=args.base_system_tokens,
    )
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
