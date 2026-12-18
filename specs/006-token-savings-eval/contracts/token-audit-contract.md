# Contracts: Token Audit Analyzer & Report (`006-token-savings-eval`)

**Feature**: `006-token-savings-eval` | **Date**: 2026-12-18

## 1. `scripts/token_audit.py`

- Functions:
  - `estimate_tokens(text: str) -> int`
  - `simulate_arms(task: BenchmarkTaskTier, iterations: int = 1, schema_overhead_per_turn: int = 350, base_system_tokens: int = 1500) -> dict[str, ArmTokenMetrics]`
  - `compare_savings(a: ArmTokenMetrics, b: ArmTokenMetrics, tier: str, scenario: str) -> SavingsComparison`
- CLI: `python scripts/token_audit.py --case04-dir <dir>` outputs structured JSON comparison matrix.

## 2. Final Report (`specs/006-token-savings-eval/token-savings-report.md`)

1. Offline A/B Comparison Table (3 Tiers × 4 Scenarios)
2. Live `agy --print --output-format json` A/B Validation Results
3. Break-Even Point, Weighted Output-Token Savings, and Escalation/Re-Read Risk Analysis
4. Practical Routing Matrix (When to Delegate vs. Frontier-Only)
