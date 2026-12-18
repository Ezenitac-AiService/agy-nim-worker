# Contracts: Extended `nim_tdd_green` & Deep Eval Report (`004-deep-model-eval`)

**Feature**: `004-deep-model-eval` | **Date**: 2026-12-18

## 1. Extended `nim_tdd_green` / `tdd-green` Contract

- Backward-compatible optional parameters added to `run_tdd_green`, `mcp_server.nim_tdd_green`, and `scripts/nim_worker.py tdd-green`:
  - `context_files: list[str] | None = None` (`--context-file` repeatable in CLI)
  - `max_tokens: int = 4096` (`--max-tokens` in CLI)
- `reasoning_effort` mapping:
  - `"none"` -> `enable_thinking=False`
  - `"low" | "medium" | "high"` -> `enable_thinking=True`
  - HTTP 400 strips both and sets `reasoning_fallback: true` in `TddGreenResult`.

## 2. Deep Eval Report (`specs/004-deep-model-eval/deep-eval-report.md`)

1. Stage 1 Screening Table (`ScreeningCandidate[]`) & Top 5 Selection Rationale
2. Stage 2 Matrix (`DeepEvalResult[]`) across `baseline`, `long_code`, `large_context` & `reasoning` vs `non-reasoning`
3. Final Role Matrix (`Primary`, `Secondary`, `Long-Context Specialist`, `Excluded`)
4. `usage.jsonl` Zero-Secret Audit
