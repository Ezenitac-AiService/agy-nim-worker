# Tasks: 워커 구조 효율 검증용 독립 4-모듈 RAG 툴킷 A/B 비교 실험

**Input**: Design documents from `/specs/011-rag-toolkit-batch-ab/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/benchmark-contract.md`, `quickstart.md`

**Tests**: 헌법 원칙 I(TDD 필수)에 따라 `tests/unit/test_case08_fixture.py` 실패 테스트(Red)를 먼저 작성하고 확인한 뒤 픽스처를 구현한다.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 서로 다른 파일이며 선행 태스크와 충돌 없이 병렬 실행 가능
- **[Story]**: `spec.md` 사용자 스토리 매핑 (`US1`, `US2`, `US3`)

---

## Phase 1: Setup

- [X] T001 Create directory layout `benchmarks/case-08-rag-toolkit-ab/{stubs,tests}` per `contracts/benchmark-contract.md`

---

## Phase 2: Foundational (TDD Red Gate)

- [X] T002 [TEST] Create `tests/unit/test_case08_fixture.py` verifying (1) presence of `BENCHMARK_SPEC.md`, `tasks_nim.json`, `tasks_groq.json`, 4 stubs, 4 frozen test files, and `run_benchmark.py`, (2) zero cross-module imports (`data-model.md` `IndependentModuleSpec.dependencies`), (3) initial stub Red state for all 4 test files, (4) `tasks_*.json` valid 4-task schema matching `run_tdd_batch` required keys (`task_spec`, `test_files`, `target_file`, `test_command`), (5) `run_benchmark.py --dry-run` exits 0 without network calls, and (6) zero leaks (`/Users/dev/`, `nvapi-`, `gsk_`, `192.168.0.175`)
- [X] T003 Confirm Red state by running `.venv/bin/pytest -q tests/unit/test_case08_fixture.py`

---

## Phase 3: User Story 1 - 공정한 독립 4-모듈 픽스처 구축 (Priority: P1) 🎯 MVP

**Goal**: ML/RAG 수업에 직결되는 독립 4-모듈 명세·스텁·동결 테스트·배치 태스크 JSON을 구축한다.

**Independent Test**: `.venv/bin/pytest -q tests/unit/test_case08_fixture.py` 통과(초기 모듈 테스트 Red, 상호 의존 0, 스키마·위생 정상).

- [X] T004 [US1] Write canonical benchmark contract `benchmarks/case-08-rag-toolkit-ab/BENCHMARK_SPEC.md` defining exact public interfaces, edge cases, error handling, and target line budgets (`150–210` lines/module) per `data-model.md` `IndependentModuleSpec`
- [X] T005 [P] [US1] Create stub `benchmarks/case-08-rag-toolkit-ab/stubs/chunker.py` and frozen test `benchmarks/case-08-rag-toolkit-ab/tests/test_chunker.py`
- [X] T006 [P] [US1] Create stub `benchmarks/case-08-rag-toolkit-ab/stubs/bm25_index.py` and frozen test `benchmarks/case-08-rag-toolkit-ab/tests/test_bm25_index.py`
- [X] T007 [P] [US1] Create stub `benchmarks/case-08-rag-toolkit-ab/stubs/log_sanitizer.py` and frozen test `benchmarks/case-08-rag-toolkit-ab/tests/test_log_sanitizer.py`
- [X] T008 [P] [US1] Create stub `benchmarks/case-08-rag-toolkit-ab/stubs/eval_metrics.py` and frozen test `benchmarks/case-08-rag-toolkit-ab/tests/test_eval_metrics.py`
- [X] T009 [P] [US1] Create `benchmarks/case-08-rag-toolkit-ab/tasks_nim.json` and `benchmarks/case-08-rag-toolkit-ab/tasks_groq.json` (single 4-task batch, `batch_timeout_seconds=180.0`, `profile`-specific notes)

**Checkpoint**: US1 fixture complete and ready for offline verification & dry-run.

---

## Phase 4: User Story 2 - 실행 하네스 구축 및 승인 기반 3-Arm 실측 (Priority: P1)

**Goal**: 동일 모델(`gemini-helium-medium`)로 `arm_a_solo`, `arm_b_nim`, `arm_b_groq` 3개 Arm을 공정하게 실행·채점·집계한다.

**Independent Test**: `--dry-run` 오프라인 통과 후, 사용자 승인하에 `--execute` 실행 시 `specs/011-rag-toolkit-batch-ab/results.json`에 모든 필수 지표(`data-model.md` `BenchmarkArmResult`)가 누락 없이 기록된다.

- [X] T010 [US2] Implement `benchmarks/case-08-rag-toolkit-ab/run_benchmark.py` supporting `--dry-run` (default, zero network), `--execute` (3 isolated temp workspaces, SHA-256 test freeze AND exact file-list check to block injected `conftest.py`/`pytest.ini`, independent `PYTHONPATH=. pytest -q -c /dev/null -p no:cacheprovider` grading, `GROQ_API_KEY` injected only from `0600` file into `arm_b_groq` subprocess env with explicit error logging or Skill CLI `nim_worker.py tdd-batch --profile groq` fallback note if MCP does not inherit env, 3 weighted cost formulas incl. Gemini 4 `1/0.05/5`, TTL status classification, sanitized JSON output)
- [X] T011 [US2] Verify Green offline gate: `.venv/bin/pytest -q tests/unit/test_case08_fixture.py` and `.venv/bin/python benchmarks/case-08-rag-toolkit-ab/run_benchmark.py --dry-run`
- [X] T012 [US2] **[APPROVAL GATE]** Present live execution plan (3 `agy` CLI runs + `nim` & `groq` worker calls on dummy fixture) and await explicit user approval before running `--execute`
- [X] T013 [US2] After approval, run `run_benchmark.py --execute` producing `specs/011-rag-toolkit-batch-ab/results.json` (respecting Groq `10 RPM / 8,000 TPM / 100 RPD` ceiling; falling back to `split_2x2` with optional cooldown ONLY on actual `>180s` timeout or Groq `HTTP 413/429`, recording `batch_mode` honestly)

**Checkpoint**: Live 3-Arm metrics collected with SHA-256 test integrity verified.

---

## Phase 5: User Story 3 - `case-07` vs `case-08` 대조 리포트 및 발행 (Priority: P2)

**Goal**: 객관적 `Go / Pivot / Kill` 판정과 `case-07-board-ab` 2×2 대조 결과를 정제 문서로 발행한다.

**Independent Test**: 보고서에 `case-07` vs `case-08` 비교표, 3종 가중 지표, TTL 준수 여부, `Go / Pivot / Kill` 판정이 누락 없이 수록되고 공개 위생 검증 통과.

- [X] T014 [US3] Write `docs/RAG_TOOLKIT_AB_REPORT.md` comparing `arm_a_solo`, `arm_b_nim`, `arm_b_groq`, and `case-07-board-ab` with objective `Go / Pivot / Kill` verdict (`data-model.md` `CrossCaseVerdict`), per-file lines, worker stats, explicit evaluation-unit note (`Model + Harness`), and honest limitations
- [X] T015 [P] [US3] Add link and concise summary row for `case-08-rag-toolkit-ab` in `docs/BOARD_AB_AND_PRIVACY_REALITY.md` and `README.md`
- [X] T016 [US3] Run full offline regression `.venv/bin/pytest -q` and hygiene check across `docs/RAG_TOOLKIT_AB_REPORT.md` and `benchmarks/case-08-rag-toolkit-ab/` using `010` `contracts/doc-hygiene-contract.md` forbidden privacy regexes (zero `/Users/dev/`, `nvapi-`, `gsk_`, `192.168.0.175`, zero forbidden privacy claims)
- [X] T017 [US3] Stage, commit, and push verified changes to `origin/main`

---

## Phase 6: Convergence

- [X] T018 Extend `benchmarks/case-08-rag-toolkit-ab/run_benchmark.py` to capture sanitized `agy_json["response"]` tail and per-arm `worker_usage` (`calls`, `retries`, `prompt_tokens`, `completion_tokens`, `duration_ms`) aggregated from `usage.jsonl` per FR-005, SC-003 (missing)
- [X] T019 After explicit user approval (and configuring `nim`/`groq` `profiles` in `~/.config/nim-worker/config.json` or using Skill CLI `nim_worker.py tdd-batch`), execute the `split_2x2` retry for `arm_b_nim` and `arm_b_groq` and record actual passing/failing metrics in `specs/011-rag-toolkit-batch-ab/results.json` per FR-005, SC-001, T013 (partial)
- [X] T020 Update `docs/RAG_TOOLKIT_AB_REPORT.md`, `docs/BOARD_AB_AND_PRIVACY_REALITY.md`, and `README.md` with the `split_2x2` retry measurements and final `Go / Pivot / Kill` verdict, then verify `.venv/bin/pytest -q` and hygiene grep before pushing per FR-006, SC-004, T014 (partial)

---

## Phase 7: Convergence (Documentation Completeness)

- [X] T021 Update `docs/FINAL_PROJECT_REPORT.md` to cover `008`–`011` (`CLASSROOM_LAB_GUIDE`, `readonly-scout`, `case-07-board-ab`, `case-08-rag-toolkit-ab` `-57.45% ~ -61.30%` `Go` result, and `MCP 3m0s` → `Skill CLI` finding) and refresh stale `92 passed` count to `110 passed` per FR-006, SC-004 (partial)
- [X] T022 Update `docs/CLASSROOM_LAB_GUIDE.md` to add `case-08-rag-toolkit-ab` to Section 6 matrix, document the `Skill CLI tdd-batch --batch-timeout 360` workaround for `agy` MCP `3m0s` timeout, add Groq `OTPM 1,000` & `gpt-oss-20b` `max_tokens_cap=2048` troubleshooting notes, and refresh stale `92 tests` count to `110 tests` per FR-006, SC-004 (partial)
- [X] T023 Update `README.md` Section 5 (`상세 문서`) to add direct links to `docs/RAG_TOOLKIT_AB_REPORT.md`, `benchmarks/case-08-rag-toolkit-ab/`, and `specs/011-rag-toolkit-batch-ab/results_summary.json` per FR-006, SC-004 (missing)
- [X] T024 Update `docs/RAG_TOOLKIT_AB_REPORT.md` and `docs/BOARD_AB_AND_PRIVACY_REALITY.md` to cross-link each other and `specs/011-rag-toolkit-batch-ab/results_summary.json`, and note the bare JSON array format (`[...]`) required by `nim_worker.py tdd-batch --tasks-file` per FR-006, FR-008 (partial)
- [X] T025 Refresh stale `92 tests` note to `110 tests` in `docs/CLASSROOM_QUICKSTART.md` (single numeric update, preserving structure/commands), then run `.venv/bin/pytest -q tests/unit/test_release_docs.py tests/unit/test_case08_fixture.py`, hygiene grep, and push to `origin/main` per SC-005 (partial)

---

## Dependencies & Execution Order

- **T001 → T002 → T003** (TDD Red gate)
- **T004 → [T005, T006, T007, T008, T009]** (parallel fixture authoring) → **T010 → T011** (offline Green + dry-run)
- **T012 [APPROVAL GATE] → T013** (live API execution only after approval)
- **T014 → T015 → T016 → T017** (report, cross-links, regression/hygiene, push)

## Implementation Strategy

- **Offline MVP (`T001`–`T011`)**: Build and verify the entire reproducible fixture and `--dry-run` harness with zero API calls.
- **Live Validation (`T012`–`T017`)**: Execute 3-Arm benchmark strictly after user approval and publish honest results.
