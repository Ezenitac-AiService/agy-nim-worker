# Data Model: 독립 4-모듈 RAG 툴킷 A/B 비교 실험

**Feature**: `011-rag-toolkit-batch-ab` | **Date**: 2026-12-20

## Entities

### 1. `IndependentModuleSpec` (4개 독립 모듈 명세)
- `module_name`: `chunker` | `bm25_index` | `log_sanitizer` | `eval_metrics`
- `source_file`: `chunker.py` | `bm25_index.py` | `log_sanitizer.py` | `eval_metrics.py`
- `test_file`: `tests/test_chunker.py` | `tests/test_bm25_index.py` | `tests/test_log_sanitizer.py` | `tests/test_eval_metrics.py`
- `dependencies`: **stdlib only**, cross-module imports **forbidden (0)**
- `target_lines`: `150`–`210` lines per module (`600`–`850` total)
- `public_contract`:
  - `chunker`: `Chunk` dataclass, `chunk_text(...)`, `chunk_documents(...)`, `summarize_chunks(...)`
  - `bm25_index`: `SearchResult` dataclass, `tokenize(...)`, `BM25Index` (`add_documents`, `search`, `batch_search`, `stats`)
  - `log_sanitizer`: `SanitizeReport` dataclass, `sanitize_text(...)`, `sanitize_record(...)`, `summarize_jsonl_lines(...)`
  - `eval_metrics`: `precision_at_k(...)`, `recall_at_k(...)`, `mrr(...)`, `ndcg_at_k(...)`, `evaluate_run(...)`, `format_markdown_report(...)`

### 2. `BenchmarkArmResult` (3개 Arm 실행 결과)
- `arm`: `arm_a_solo` | `arm_b_nim` | `arm_b_groq`
- `model`: `gemini-helium-medium` (frontier)
- `worker_profile`: `null` | `nim` (`qwen/qwen4-35b-a3b`) | `groq` (`qwen/qwen3.8-27b`)
- `batch_mode`: `solo` | `single_4` | `split_2x2`
- `pytest_summary`: independent run (`passed`, `skipped==0`, `hashes_unchanged==true`)
- `lines_by_file`: dict[str, int] & `generated_total_lines`
- `wall_seconds` & `inner_duration_seconds`
- `tokens`: `input_tokens`, `cache_read_tokens`, `output_tokens`, `thinking_tokens`, `total_tokens`
- `weighted_cost`: `w_1_02_4`, `w_1_01_5`, `w_gemini4_1_005_5`
- `worker_usage`: `calls`, `retries`, `prompt_tokens`, `completion_tokens`, `duration_ms`
- `ttl_status`: `safe_le_180s` | `warn_181_300s` | `expired_gt_300s`

### 3. `CrossCaseVerdict` (`case-07` vs `case-08` 판정)
- `go_criteria`: 100% pass (`skipped==0`, no tamper) AND `wall_seconds <= 180` AND weighted cost lower than `arm_a_solo`
- `pivot_criteria`: output tokens substantially reduced BUT total weighted cost or wall-clock roughly tied
- `kill_criteria`: worse than `arm_a_solo` in both weighted cost and wall-clock time
- `verdict_nim` / `verdict_groq`: `Go` | `Pivot` | `Kill`
