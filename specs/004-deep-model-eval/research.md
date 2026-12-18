# Research & Design Decisions: 004-deep-model-eval

**Feature**: `004-deep-model-eval` | **Date**: 2026-12-18

## 1. Extending `worker_core`, MCP, and Skill CLI (Offline TDD First)

- **`context_files` in `run_tdd_green` / `nim_tdd_green` / `tdd-green`**:
  - Add optional `context_files: list[str] | None = None` to `run_tdd_green`, `mcp_server.nim_tdd_green`, and `scripts/nim_worker.py tdd-green` (`--context-file`).
  - Validate every entry with `validate_context_file(root_path, rel)` (confines to `repo_root` and blocks sensitive patterns + symlinks).
- **`max_tokens` in `run_tdd_green` / `nim_tdd_green`**:
  - Add optional `max_tokens: int = 4096` (must be `>= 1`).
- **`reasoning_effort` <-> `enable_thinking` Mapping**:
  - In `core.py`, when `reasoning_effort == "none"`, pass `enable_thinking=False`; when `reasoning_effort in {"low", "medium", "high"}`, pass `enable_thinking=True`. Existing HTTP 400 fallback in `client.py` automatically strips both fields if unsupported, and `ChatResult` / `TddGreenResult` records `reasoning_fallback: bool` so `unsupported_fallback` is visible in `DeepEvalResult`.

## 2. Stage 1 Sequential Screening (`>= 2.5s` Pacing)

- Query `GET /v1/models` once, exclude `nvidia/nemotron-3-ultra-550b-a55b` and obvious non-chat models (`embed`, `rerank`, `pii`, `detector`, `calibration`, `safety`, `guard`, `translate`, `parse`, `ocr`, `video-detector`).
- Test each remaining candidate sequentially (`NIM_MIN_INTERVAL_SECONDS=2.5`, `max_tdd_iterations=3`) on a fast baseline task (`parse_kv`), isolating per-model `repo_root` under `/Users/dev/DEV/nim-pilot-app/case-04-deep-eval/screening/<slug>/`.
- Never abort the sweep on a single model's HTTP 400/404/5xx/timeout; record the error and continue.
- Rank candidates by: `passed` -> `iterations` (`pass@1` preferred) -> `static_quality_score` -> `duration_ms`, and select Top 5 ensuring `qwen/qwen4-35b-a3b` and `z-ai/glm-5.3-flash` are included as baseline anchors.

## 3. Stage 2 Deep Evaluation Tasks

1. **Baseline**: `LRUCache` (`~30-45 lines`).
2. **Long-Code Generation (`~120+ lines`)**: `OrderWorkflowEngine` (`OrderStatus` enum, custom `OrderError` / `InvalidTransitionError`, `OrderItem` / `Order` dataclasses, `OrderEngine` with create, add_item, apply_discount, pay, ship, cancel, refund, summary_report, state-transition validation). Evaluated at `max_tokens=4096` first, with `8192` comparison retry if truncated/empty.
3. **Large-Context (`~10KB–15KB` across 3–4 `context_files`)**: Domain models, pricing rules, audit policy, and repository interface passed via `context_files=[...]` to `nim_tdd_green` to implement `BillingService` honoring all cross-file rules.
4. **Reasoning vs. Non-Reasoning**: Run each Top 5 model in both `reasoning` (`reasoning_effort="high"`) and `non-reasoning` (`reasoning_effort="none"`) modes on the deep tasks to compare latency, completion tokens, `reasoning_fallback`, and quality.
