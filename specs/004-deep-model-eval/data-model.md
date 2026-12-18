# Data Model: 004-deep-model-eval

**Feature**: `004-deep-model-eval` | **Date**: 2026-12-18

## 1. ScreeningCandidate

| Field | Type | Constraints |
|---|---|---|
| `model` | `str` | From `GET /v1/models` |
| `filtered_reason` | `str \| None` | Non-null if skipped as non-chat/excluded |
| `passed` | `bool` | Baseline screening pass (`<= 3` iterations) |
| `iterations` | `int` | `0..3` |
| `duration_ms` | `int` | Total elapsed ms |
| `static_quality_score` | `int` | `0..100` |
| `error` | `str \| None` | Masked error if model failed/unsupported |
| `selected_top5` | `bool` | Included in Stage 2 |

## 2. DeepEvalTask

| Field | Type | Constraints |
|---|---|---|
| `task_id` | `str` | `"baseline_lru"`, `"long_order_engine"`, `"large_ctx_billing"` |
| `category` | `Literal["baseline", "long_code", "large_context"]` | Task tier |
| `context_files` | `list[str]` | Validated inside `repo_root` |
| `test_file` | `str` | Anti-gaming pytest suite |
| `target_file` | `str` | Target module path |

## 3. DeepEvalResult

| Field | Type | Constraints |
|---|---|---|
| `model` | `str` | Top 5 model ID |
| `reasoning_mode` | `Literal["reasoning", "non-reasoning", "unsupported_fallback"]` | Effective mode |
| `task_id` | `str` | Matches `DeepEvalTask.task_id` |
| `max_tokens` | `int` | `4096` (or `8192` retry) |
| `passed` | `bool` | `<= 3` iterations |
| `iterations` | `int` | `1..3` |
| `duration_ms` | `int` | Elapsed ms |
| `prompt_tokens` | `int` | Cumulative prompt tokens |
| `completion_tokens` | `int` | Cumulative completion tokens |
| `output_lines` | `int` | Line count of generated `target_file` |
| `truncated_or_empty` | `bool` | True if empty `content` or `SyntaxError` truncation |
| `static_quality_score` | `int` | `0..100` via `scripts/audit_quality.py` |
| `blind_review_grade` | `Literal["A", "B", "C", "F"]` | Anonymized `git diff` review grade |
