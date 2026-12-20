# Benchmark Specification: `case-08-rag-toolkit-ab`

## Overview
Build 4 **completely independent**, pure-Python stdlib modules for a RAG/document-processing toolkit.
- **No cross-module imports** between `chunker.py`, `bm25_index.py`, `log_sanitizer.py`, and `eval_metrics.py`.
- **No third-party dependencies** (Python 3.12 stdlib only).
- **Do NOT modify `tests/`** files.
- Target substantial, clean, well-structured implementations (~150–210 lines per module) covering validation, edge cases, deterministic ordering, and summary helpers.

## Module 1: `chunker.py` (`tests/test_chunker.py`)
- `Chunk` (frozen dataclass): `chunk_id: str`, `doc_id: str`, `index: int`, `text: str`, `start_char: int`, `end_char: int`, `metadata: dict[str, Any]`
- `chunk_text(text: str, *, doc_id: str = "doc", chunk_size: int = 200, overlap: int = 40, respect_sentences: bool = True, metadata: dict[str, Any] | None = None) -> list[Chunk]`
  - Validates `chunk_size > 0`, `0 <= overlap < chunk_size`; raises `ValueError` otherwise.
  - Empty / whitespace-only text returns `[]`.
  - Normalizes `\r\n` / `\r` to `\n`.
  - When `respect_sentences=True`, prefers breaking cleanly on sentence boundaries (`. `, `! `, `? `, `\n`) inside the window (falling back to whitespace, then hard split).
  - Preserves accurate `start_char` / `end_char` indices, deterministic `chunk_id` (`f"{doc_id}#c{index}"`), sequential `index` starting at 0, and a **copied** `metadata` dict per chunk (mutating caller dict must not affect chunks).
- `chunk_documents(documents: list[dict[str, Any]], *, chunk_size: int = 200, overlap: int = 40, respect_sentences: bool = True) -> list[Chunk]`
  - Each item requires `"id"` and `"text"`; optional `"metadata"`.
- `summarize_chunks(chunks: list[Chunk]) -> dict[str, Any]`
  - Returns `count`, `total_chars`, `avg_chars`, `min_chars`, `max_chars`, `doc_count` (zeros for empty list).

## Module 2: `bm25_index.py` (`tests/test_bm25_index.py`)
- `SearchResult` (frozen dataclass): `doc_id: str`, `score: float`, `text: str`, `metadata: dict[str, Any]`, `matched_terms: tuple[str, ...]`
- `tokenize(text: str, *, lowercase: bool = True, min_len: int = 1, stopwords: set[str] | None = None) -> list[str]`
  - Extracts alphanumeric + Hangul tokens using regex `[A-Za-z0-9가-힣]+`.
- `BM25Index(k1: float = 1.5, b: float = 0.75, stopwords: set[str] | None = None)`
  - Validates `k1 >= 0`, `0.0 <= b <= 1.0`.
  - `add_documents(documents: list[dict[str, Any]]) -> int`: adds docs with `"id"`, `"text"`, optional `"metadata"`; updates existing `doc_id` cleanly without inflating corpus size; returns count added/updated.
  - `remove_document(doc_id: str) -> bool`: removes document if present, updates stats.
  - `search(query: str, *, top_k: int = 5, metadata_filter: dict[str, Any] | None = None) -> list[SearchResult]`: Okapi BM25 scoring with deterministic tie-breaking (`score` desc, `doc_id` asc), `top_k > 0` validation, positive-score matches only, optional exact-match `metadata_filter`.
  - `batch_search(queries: list[str], *, top_k: int = 5, metadata_filter: dict[str, Any] | None = None) -> dict[str, list[SearchResult]]`.
  - `stats() -> dict[str, Any]`: `doc_count`, `vocab_size`, `avg_doc_len`, `total_tokens`.

## Module 3: `log_sanitizer.py` (`tests/test_log_sanitizer.py`)
- `SanitizeReport` (frozen dataclass): `text: str`, `replacements: dict[str, int]`, `total_redactions: int`
- Masks the following categories (with distinct placeholders):
  - `api_key`: OpenAI (`sk` + `-`), NVIDIA (`nvapi` + `-`), Groq (`gsk` + `_`), AWS (`AKIA` + 16 alnum), GitHub (`ghp` + `_`) key prefixes → `[REDACTED:API_KEY]`
  - `jwt`: 3-part base64url JWTs (`eyJ...`) → `[REDACTED:JWT]`
  - `db_uri`: `postgres://`, `postgresql://`, `mysql://`, `mongodb://`, `redis://` URIs with credentials → `[REDACTED:DB_URI]`
  - `email`: email addresses → `[REDACTED:EMAIL]`
  - `ipv4`: IPv4 addresses (optionally preserving `127.0.0.1` when `preserve_loopback=True`) → `[REDACTED:IPV4]`
  - `phone`: Korean/international phone formats like `010-1234-5678` → `[REDACTED:PHONE]`
- `sanitize_text(text: str, *, preserve_loopback: bool = False) -> SanitizeReport`
- `sanitize_record(record: Any, *, preserve_loopback: bool = False) -> tuple[Any, dict[str, int]]`
  - Recursively sanitizes strings inside dicts/lists/tuples without mutating the input; also redacts values for sensitive keys (`api_key`, `password`, `secret`, `token`, `authorization`) when non-empty.
- `summarize_jsonl_lines(lines: list[str], *, preserve_loopback: bool = False) -> dict[str, Any]`
  - Parses JSONL safely (counts malformed lines as `parse_errors`), sanitizes records, tallies `level` counts if present, returns `total_lines`, `valid_records`, `parse_errors`, `level_counts`, `redaction_counts`, `total_redactions`, `sanitized_records`.

## Module 4: `eval_metrics.py` (`tests/test_eval_metrics.py`)
- `precision_at_k(ranked_ids: list[str], relevant_ids: set[str], k: int) -> float`
- `recall_at_k(ranked_ids: list[str], relevant_ids: set[str], k: int) -> float`
- `mrr(ranked_ids: list[str], relevant_ids: set[str]) -> float`
- `ndcg_at_k(ranked_ids: list[str], relevant_ids: set[str] | dict[str, float], k: int) -> float`
  - Supports binary relevance (`set[str]`) and graded relevance (`dict[str, float]`).
  - Validates `k > 0`; handles empty `relevant_ids` gracefully returning `0.0`; ignores duplicate IDs in `ranked_ids` (counts only first occurrence).
- `evaluate_run(queries: list[dict[str, Any]], *, ks: tuple[int, ...] = (1, 3, 5)) -> dict[str, Any]`
  - Each item has `"query_id"`, `"ranked_ids"`, `"relevant_ids"`.
  - Returns `query_count`, `ks`, `macro` (averaged `precision@k`, `recall@k`, `ndcg@k`, `mrr`), `per_query` list.
- `format_markdown_report(result: dict[str, Any], *, title: str = "RAG Evaluation Report") -> str`
  - Produces a clean Markdown summary table with macro metrics formatted to 4 decimal places.
