# Research & Measurement Design: 006-token-savings-eval

**Feature**: `006-token-savings-eval` | **Date**: 2026-12-18

## 1. Offline Deterministic Token Model (`scripts/token_audit.py`)

- **Token Estimation**: Use a deterministic code-aware estimator (`max(1, round(len(text) / 3.5))` calibrated against actual `case-04` NIM `prompt_tokens`/`completion_tokens` ratios, zero external dependencies).
- **MCP Tool Schema Overhead**: Measure the exact serialized JSON length of `nim_status`, `nim_ask`, `nim_tdd_green` schemas (~320–400 tokens per frontier turn when MCP tools are loaded).
- **Multi-Turn Cumulative Context Modeling**:
  - **Arm A (`frontier_only`)**: Turn 1 reads spec + context + test files and outputs full implementation; Turn 2+ (on failure) re-sends entire prior conversation + test error output and outputs revised full implementation (quadratic context accumulation).
  - **Arm B (`frontier_plus_worker`)**: Turn 1 sends compact `nim_tdd_green` tool call (file paths + short `task_spec`) and receives compact JSON (~120 tokens, `diff_stat` only). Intermediate 1–3 retries stay completely inside `nim-worker`.
  - **Anti-Pattern (`worker_plus_reread`)**: Arm B + Frontier calls `read_file` on generated code (adds full file tokens back to Frontier input).
  - **Worst-Case (`worker_fail_escalation`)**: Arm B fails after 3 retries -> Frontier receives `last_error_tail` + reads generated file + fixes directly (measures exact net overhead).

## 2. Live `agy --print --output-format json` A/B Measurement

- After explicit user approval, run controlled A/B pairs in `/Users/dev/DEV/nim-pilot-app/case-05-token-ab/` using `agy --print --output-format json --mode accept-edits` (Arm A: direct implementation without calling `nim-worker`; Arm B: delegating to `nim_tdd_green` / Skill CLI) and extract actual token/usage/duration telemetry from the JSON output (or conversation transcript if usage fields differ).
