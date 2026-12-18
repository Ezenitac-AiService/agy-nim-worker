# Tasks: 프론티어-워커 토큰 효율 극대화 및 자동 품질·무결성 개선 (`007-worker-token-efficiency`)

**Input**: Design documents from `/specs/007-worker-token-efficiency/`
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/worker-efficiency-contract.md`, `quickstart.md`
**Constitution Gates**: I (TDD 필수 — `[TEST]` Red → `[IMPL]` Green), II (오프라인 모의 검증 우선), IV (비파괴·승인 원칙 — 실측 `agy` 배치 A/B 전 승인 게이트), V (API 키·비밀 보호 및 NVIDIA 키 도메인 격리), VI (민감 파일 차단 및 테스트 무결성)

---

## Phase 1: User Story 2 & 3 — Quality & Integrity Gate (`src/nim_worker/quality_gate.py`) (Priority: P1)

**Goal**: Implement tamper-evident test hashing, `pytest` pass/skip invariants, Python AST anti-reward-hacking heuristics, non-Python fallback, and `<= 1KB` deterministic `QualityGateSummary` payloads.

- [ ] T001 [TEST] [US2] [US3] Create failing unit tests in `tests/unit/test_quality_gate.py` covering SHA-256 test-file tampering detection, `pytest` pass/skip count parsing (`passed == 0` and `skipped > 0` Hard-Fail), Python AST anti-cheat detection (`os._exit`, `sys.exit`, `__import__`, `getattr` bypass, `pytest.skip`), non-blocking quality flags (unused import, float-money heuristic), non-Python runner fallback, public symbol cap (`<= 15` + `... (+N more)`), `<= 1024`-byte summary cap, and secret masking; confirm Red failure with `.venv/bin/pytest -q tests/unit/test_quality_gate.py`
- [ ] T002 [IMPL] [US2] [US3] Implement `src/nim_worker/quality_gate.py` conforming to `contracts/worker-efficiency-contract.md` and `data-model.md` constrained fields: `QualityGateSummary` (`QualityGateSummary.passed`, `QualityGateSummary.passed_tests >= 1` for passing pytest, `QualityGateSummary.skipped_tests == 0` unless allowed, `QualityGateSummary.test_files_intact`, `QualityGateSummary.hard_fail_reasons`, `QualityGateSummary.diff_stat <= 200 chars`, `QualityGateSummary.public_symbols <= 15`, `QualityGateSummary.warning_count >= 0`, `QualityGateSummary.quality_flags`, `QualityGateSummary.checkpoint_review_recommended`, `QualityGateSummary.summary_bytes <= 1024`), plus `snapshot_test_hashes`, `verify_test_hashes`, `parse_pytest_counts`, `inspect_python_code`, and `build_quality_gate_summary`; confirm Green with `.venv/bin/pytest -q tests/unit/test_quality_gate.py`

---

## Phase 2: User Story 5 — Provider-Agnostic Profiles & Credential Domain Pinning (Priority: P2)

**Goal**: Support named `profiles` (`nim`, `local`, custom OpenAI-compatible) in `config.json` with URL-derived `is_local`, strict `NVIDIA_API_KEY` domain pinning (`*.nvidia.com` only), and full legacy flat-config backward compatibility.

- [ ] T003 [TEST] [US5] Create failing unit tests in `tests/unit/test_profiles.py` verifying legacy flat `config.json` compatibility, named `profiles` (`nim`, `groq`, `local`, `team_gpu`), read-only URL-derived `network_scope` & `is_local` (rejecting plaintext `http://` for public hosts, cloud metadata link-local `http://169.254.169.254/v1`, AND private LAN without `allow_private_lan_http=True`; allowing strict RFC 1918 private LAN HTTP with `allow_private_lan_http=True`), `max_tokens_cap` clamping (Groq 8,000 TPM safety), HTTP 413 error guidance, `api_key_required=False` on loopback/LAN, strict prevention of sending `NVIDIA_API_KEY` / `api_key` file to non-`*.nvidia.com` endpoints, custom `api_key_env` (`GROQ_API_KEY`) resolution, and identical sensitive-file blocking on `local`/`team_gpu`; confirm Red failure with `.venv/bin/pytest -q tests/unit/test_profiles.py`
- [ ] T004 [IMPL] [US5] Extend `src/nim_worker/config.py`, `src/nim_worker/credentials.py`, and `src/nim_worker/client.py` (optional auth header omission when `api_key is None` + HTTP 413 TPM/payload guidance) conforming to `contracts/worker-efficiency-contract.md` and `data-model.md` constrained fields: `WorkerProfile` (`WorkerProfile.name`, `WorkerProfile.base_url`, `WorkerProfile.default_model`, `WorkerProfile.api_key_required`, `WorkerProfile.api_key_env`, `WorkerProfile.min_interval_seconds >= 0.0`, `WorkerProfile.max_tokens_cap >= 256 | None`, `WorkerProfile.allow_private_lan_http`, `WorkerProfile.network_scope` in `loopback|private_lan|public_https`, `WorkerProfile.is_local` derived strictly from `network_scope`), plus `load_credentials_for_profile`; confirm Green with `.venv/bin/pytest -q tests/unit/test_profiles.py`

---

## Phase 3: User Story 1, 2 & 3 — Batch TDD Delegation (`nim_tdd_batch` / `tdd-batch`) & Lightweight Guidance (Priority: P1) 🎯 MVP

**Goal**: Add `run_tdd_batch` in `core.py`, integrate `quality_gate` into `run_tdd_green`, expose `nim_tdd_batch` MCP tool and `tdd-batch` Skill CLI, and update `GEMINI.md.template` and `SKILL.md` with lightweight routing and zero-re-read rules.

- [ ] T005 [TEST] [US1] [US2] [US3] Create failing unit & mock-server integration tests in `tests/unit/test_tdd_batch.py` covering `run_tdd_batch` (`1`–`10` task bounds, duplicate `target_file` rejection, 3-task batch success with single compact report, `continue-on-error` default vs `fail_fast=True`, `batch_timeout_seconds` partial preservation, `local` profile execution against `MockNimServer` without `NVIDIA_API_KEY`, Hard-Fail on tampered test or `os._exit` cheat), `mcp_server.nim_tdd_batch` JSON output, and Skill CLI `tdd-batch`; confirm Red failure with `.venv/bin/pytest -q tests/unit/test_tdd_batch.py`
- [ ] T006 [IMPL] [US1] [US2] [US3] Implement `run_tdd_batch` and integrate `quality_gate` + optional `profile` parameter in `src/nim_worker/core.py`, `src/nim_worker/mcp_server.py` (`nim_tdd_batch`), and `.agents/skills/nim-worker/scripts/nim_worker.py` (`tdd-batch`, `--profile`) conforming to `contracts/worker-efficiency-contract.md` and `data-model.md` constrained fields: `BatchTaskItem` (`BatchTaskItem.task_id`, `BatchTaskItem.task_spec`, `BatchTaskItem.target_file` unique per batch, `BatchTaskItem.test_files`, `BatchTaskItem.test_command`, `BatchTaskItem.context_files`, `BatchTaskItem.max_tokens >= 256`) and `BatchExecutionReport` (`BatchExecutionReport.ok`, `BatchExecutionReport.profile`, `BatchExecutionReport.is_local`, `BatchExecutionReport.total_tasks` in `1..10`, `BatchExecutionReport.passed_count`, `BatchExecutionReport.failed_count`, `BatchExecutionReport.skipped_count`, `BatchExecutionReport.timed_out`, `BatchExecutionReport.fail_fast`, `BatchExecutionReport.total_worker_tokens`, `BatchExecutionReport.tasks`); confirm Green with `.venv/bin/pytest -q tests/unit/test_tdd_batch.py`
- [ ] T007 [IMPL] [US3] Update `templates/GEMINI.md.template` and `.agents/skills/nim-worker/SKILL.md` per `FR-005` (remove mandatory per-session `nim_status` startup call, raise single-task delegation threshold to `150+` lines or multi-task batch `150+` lines / `10KB+` context / heavy retry logs, prioritize `nim_tdd_batch` with `180s` 5-min-cache-TTL-safe timeout, prohibit `read_file` on passing worker outputs, document `tdd-batch` and `--profile local`), add explicit template-rule assertions in `tests/unit/test_tdd_batch.py`, and verify existing init/template tests pass via `.venv/bin/pytest -q tests/integration/test_init_project.py tests/unit/test_release_docs.py`

---

## Phase 4: User Story 4 & 6 — Long-Context (100k+) Batch Token Audit & Classroom Report Kit (Priority: P2)

**Goal**: Extend `scripts/token_audit.py` to model 100k+ long-context 3-way batch economics (Solo Per-Task vs Solo Batched vs Worker Batched + Zero Re-Read), compute exact break-even output token thresholds, and emit a deterministic classroom-ready Markdown report.

- [ ] T008 [TEST] [US4] [US6] Extend `tests/unit/test_token_audit.py` with failing tests for `simulate_long_context_batch` (`LongContextBatchComparison` fields, verifying 100k+ context + 5 medium/long tasks >= 2,500 output tokens achieves `>= 60%` savings vs solo per-task and `>= 20%` vs solo batched, `break_even_total_output_tokens`, plus `cache_ttl_expired=True` 5-min cache TTL penalty inversion) and CLI `--long-context-batch --markdown-out` classroom Markdown report generation; confirm Red failure with `.venv/bin/pytest -q tests/unit/test_token_audit.py`
- [ ] T009 [IMPL] [US4] [US6] Extend `scripts/token_audit.py` conforming to `contracts/worker-efficiency-contract.md` and `data-model.md` constrained fields: `LongContextBatchComparison` (`LongContextBatchComparison.context_tokens`, `LongContextBatchComparison.batch_size >= 2`, `LongContextBatchComparison.per_task_output_tokens >= 1`, `LongContextBatchComparison.solo_per_task_weighted_cost`, `LongContextBatchComparison.solo_batched_weighted_cost`, `LongContextBatchComparison.worker_batched_weighted_cost`, `LongContextBatchComparison.savings_vs_solo_per_task_pct`, `LongContextBatchComparison.savings_vs_solo_batched_pct`, `LongContextBatchComparison.break_even_total_output_tokens`), plus `cache_ttl_expired` modeling, `render_classroom_markdown_report` (including honest 3-pillar value framing & upfront model routing guidance), and `--long-context-batch` / `--markdown-out` CLI flags; confirm Green with `.venv/bin/pytest -q tests/unit/test_token_audit.py`
- [ ] T010 [US4] [US6] Run offline classroom report generation via `.venv/bin/python scripts/token_audit.py --case04-dir /Users/dev/DEV/nim-pilot-app/case-04-deep-eval/deep/qwen4/non_reasoning --long-context-batch --markdown-out specs/007-worker-token-efficiency/efficiency-benchmark-report.md` and run full offline regression suite `.venv/bin/pytest -q`

**Checkpoint**: All offline features, tests, profiles, batch delegation, integrity gates, and deterministic classroom report are 100% implemented and verified offline with zero API spend.

---

## ⛔ APPROVAL CHECKPOINT (Constitution Principle IV)

> **STOP BEFORE PHASE 5**: Executing live `agy --output-format json --print` 3-task batch A/B cross-validation consumes real frontier agent quota and NVIDIA NIM calls. Present the offline test & 100k+ batch benchmark results and obtain explicit user approval before executing `T011`.

---

## Phase 5: User Story 6 — Live `agy` 3-Task Batch A/B Cross-Validation & Final Hygiene (Priority: P2)

- [ ] T011 [US6] Prepare isolated 3-task paired workspaces (`arm_a_batch3_solo` vs `arm_b_batch3_worker`) under `/Users/dev/DEV/nim-pilot-app/case-06-batch-ab/`, execute `agy --output-format json --print` for Arm A (frontier solo implementing all 3 modules) and Arm B (frontier calling `nim_tdd_batch` once without re-reading generated files), verify all 3 test suites pass independently with `PYTHONPATH=. pytest -q`, and append the live 3-task batch A/B cross-validation section to `specs/007-worker-token-efficiency/efficiency-benchmark-report.md`
- [ ] T012 [US6] Verify zero secret leakage (`nvapi-`) and zero local user absolute paths (`/Users/dev/`) in `specs/007-worker-token-efficiency/efficiency-benchmark-report.md` (and `usage.jsonl`), and run full offline regression suite `.venv/bin/pytest -q`

---

## Dependencies & Execution Order

- **Phase 1 (`T001` → `T002`)** & **Phase 2 (`T003` → `T004`)**: Independent foundational TDD slices; both precede Phase 3.
- **Phase 3 (`T005` → `T006` → `T007`)**: Integrates `quality_gate.py` + `profiles` into `core.py` (`run_tdd_batch`), `mcp_server.py`, Skill CLI, and lightweight templates.
- **Phase 4 (`T008` → `T009` → `T010`)**: Offline 100k+ batch economics + deterministic classroom Markdown report + full regression.
- **⛔ Approval Gate**: Mandatory stop before Phase 5 (`T011`).
- **Phase 5 (`T011` → `T012`)**: Approval-gated live `agy` 3-task batch A/B cross-validation + final secret/path hygiene & regression.
