# Data Model: 006-token-savings-eval

**Feature**: `006-token-savings-eval` | **Date**: 2026-12-18

## 1. BenchmarkTaskTier

| Field | Type | Constraints |
|---|---|---|
| `tier` | `Literal["small", "long_code", "large_context"]` | Task complexity tier |
| `spec_tokens` | `int` | `>= 1` |
| `context_tokens` | `int` | `>= 0` |
| `test_tokens` | `int` | `>= 1` |
| `code_tokens` | `int` | `>= 1` (generated implementation size) |
| `error_tail_tokens` | `int` | `>= 0` (per failed test iteration) |

## 2. ArmTokenMetrics

| Field | Type | Constraints |
|---|---|---|
| `arm` | `Literal["frontier_only", "frontier_plus_worker", "worker_plus_reread", "worker_fail_escalation"]` | Execution arm |
| `turns` | `int` | `>= 1` |
| `schema_overhead_tokens` | `int` | `>= 0` (MCP tool definitions × turns) |
| `frontier_input_tokens` | `int` | Cumulative input tokens across turns |
| `frontier_output_tokens` | `int` | Cumulative output tokens across turns |
| `frontier_total_tokens` | `int` | `frontier_input_tokens + frontier_output_tokens` |
| `worker_total_tokens` | `int` | Offloaded NIM worker tokens (`0` for `frontier_only`) |

## 3. SavingsComparison

| Field | Type | Constraints |
|---|---|---|
| `tier` | `str` | Matches `BenchmarkTaskTier.tier` |
| `scenario` | `Literal["pass_1", "pass_2_fix", "fail_3_escalation", "reread_antipattern"]` | Scenario key |
| `input_savings_pct` | `float` | `(A_in - B_in) / A_in * 100` |
| `output_savings_pct` | `float` | `(A_out - B_out) / A_out * 100` |
| `total_savings_pct` | `float` | `(A_tot - B_tot) / A_tot * 100` |
| `weighted_cost_savings_pct` | `float` | Assuming `4x` output-to-input token cost ratio |
| `break_even_reached` | `bool` | `total_savings_pct > 0` |
| `verdict` | `str` | Human-readable routing verdict |
