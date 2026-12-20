# Contract: `case-08-rag-toolkit-ab` Fixture & Results

**Feature**: `011-rag-toolkit-batch-ab` | **Date**: 2026-12-20

## 1. Repository Fixture Layout

```text
benchmarks/case-08-rag-toolkit-ab/
├── BENCHMARK_SPEC.md          # 4개 모듈 계약 명세 (Arm A/B 공통 정본)
├── tasks_nim.json             # nim_tdd_batch 입력 (4-task single batch)
├── tasks_groq.json            # groq용 4-task single batch (실패 시 2+2 분할용 가이드 포함)
├── stubs/
│   ├── chunker.py
│   ├── bm25_index.py
│   ├── log_sanitizer.py
│   └── eval_metrics.py
├── tests/
│   ├── test_chunker.py
│   ├── test_bm25_index.py
│   ├── test_log_sanitizer.py
│   └── test_eval_metrics.py
└── run_benchmark.py           # --dry-run (기본, API 미호출) / --execute (승인 후만 실행)
```

## 2. Fairness & Integrity Rules

1. Every arm starts from an **identical clean copy** of `stubs/`, `tests/`, and `BENCHMARK_SPEC.md` (verified by SHA-256 baseline).
2. Cross-module imports inside `stubs/` / generated modules are **0**.
3. `tests/` SHA-256 hashes AND exact file listing MUST match before and after every arm execution (blocking injected `conftest.py` / `pytest.ini` environment leakage).
4. Independent grading runs `PYTHONPATH=. pytest -q -c /dev/null -p no:cacheprovider` and requires `exit_code == 0`, `skipped == 0`, and all 4 test files passing.
5. `run_benchmark.py` defaults to `--dry-run` (zero external network/API calls); `--execute` runs only after explicit user approval.

## 3. Public Hygiene

- Zero personal paths (`/Users/dev/`), API key prefixes (`nvapi-`, `gsk_`), or internal LAN IPs (`192.168.0.175`) anywhere in `benchmarks/case-08-rag-toolkit-ab/` or `docs/RAG_TOOLKIT_AB_REPORT.md`.
- Output JSON of live runs stores sanitized relative paths and numeric metrics only (no raw secrets or env dumps).
