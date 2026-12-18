---

description: "Actionable, TDD-first dependency-ordered task list for agy-nim-worker"
---

# Tasks: 단독 NVIDIA NIM 원격 워커 (agy-nim-worker)

**Input**: Design documents from `/specs/001-nvidia-nim-worker/`
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/mcp-and-skill-contract.md`, `quickstart.md`

**Tests**: **MANDATORY (Constitution Principle I — TDD 필수)**. Every `[IMPL]` task MUST be preceded by its corresponding `[TEST]` task, and the `[TEST]` task MUST be executed and confirmed failing (Red) before writing implementation code.

**Organization**: Offline-verifiable tasks (Phase 1–7) are completed and verified 100% offline first. Global `~/.gemini/config/mcp_config.json` registration and live NVIDIA NIM API smoke tests are strictly gated behind an explicit user approval checkpoint in Phase 8.

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Maps to User Stories in `spec.md` (`[US1]`–`[US5]`; omitted in Setup, Foundational, and Polish/Approval phases)
- **`[TEST]` / `[IMPL]`**: Explicit TDD Red/Green phase tags

---

## Phase 1: Setup (Project Initialization)

**Purpose**: Initialize isolated Python `3.12.13` environment via `uv 0.14.0` and create project skeleton.

- [X] T001 Create project directory layout (`src/nim_worker/`, `tests/unit/`, `tests/integration/`, `tests/contract/`, `.agents/skills/nim-worker/scripts/`, `templates/`) at repository root
- [X] T002 Create `pyproject.toml` defining Python `>=3.12`, `mcp` SDK dependency, `pytest` dev dependency, and `nim_worker` package entrypoints in `/Users/dev/DEV/agy-nim-worker/pyproject.toml`
- [X] T003 Initialize `.venv` with `uv venv --python 3.12 .venv` and install editable package + dependencies (`uv pip install -e ".[dev]"`), then record installed `mcp` SDK version (`v1` vs `v2`) in `specs/001-nvidia-nim-worker/research.md`
- [X] T004 [P] Create package marker `src/nim_worker/__init__.py`

---

## Phase 2: Foundational Core (`worker_core` Primitives — Offline TDD)

**Purpose**: Core configuration, credential loading/masking, security confinement, `fcntl.flock` throttling, OpenAI-compatible HTTP client, and `usage.jsonl` logging.

**⚠️ CRITICAL**: No User Story work (`US1`–`US5`) can begin until Phase 2 passes 100% offline.

### Config & Credentials (`config.py`, `credentials.py`)

- [X] T005 [P] [TEST] Write failing unit tests for `WorkerConfig` defaults, `config.json` loading, env overrides (`NIM_BASE_URL`, `NIM_MODEL`, `NIM_CONFIG_DIR`, `NIM_STATE_DIR`), and `base_url`/timeout/interval validation in `tests/unit/test_config.py`
- [X] T006 [IMPL] Implement `WorkerConfig` (`data-model.md`: `WorkerConfig.base_url`, `WorkerConfig.model`, `WorkerConfig.timeout_seconds`, `WorkerConfig.min_interval_seconds`, `WorkerConfig.max_http_retries`, `WorkerConfig.max_tdd_iterations`, `WorkerConfig.test_timeout_seconds`, `WorkerConfig.state_dir`, `WorkerConfig.config_dir`) in `src/nim_worker/config.py`
- [X] T007 [P] [TEST] Write failing unit tests for `CredentialSource` priority (`NVIDIA_API_KEY` env -> `0600` `api_key` file), immediate rejection on `0644`/wider permissions, empty/whitespace key rejection, and secret masking in `tests/unit/test_credentials.py`
- [X] T008 [IMPL] Implement `CredentialSource` (`data-model.md`: `CredentialSource.configured`, `CredentialSource.source`, `CredentialSource.key_file_path`, `CredentialSource.key_file_mode`, `CredentialSource.error`) and global secret masker in `src/nim_worker/credentials.py`

### Security & Execution Guardrails (`security.py`)

- [X] T009 [P] [TEST] Write failing unit tests for `repo_root` confinement (`..`, external absolute paths, symlink escape), sensitive file pattern blocking (`.env*`, `*.pem`, `*.key`, `*secret*`, `*credential*`, `id_rsa*`, symlink-to-sensitive), single markdown fence stripping, and `test_command` whitelist + safe-flag validation (`-c`/`-e`/`-o`/`--eval`/shell metacharacter rejection) in `tests/unit/test_security.py`
- [X] T010 [IMPL] Implement path confinement, symlink-aware sensitive file filter, markdown code-fence stripper, and `test_command` validator in `src/nim_worker/security.py`

### Rate-Limit Slot Reservation (`throttle.py`)

- [X] T011 [P] [TEST] Write failing unit tests for `fcntl.flock` slot reservation (`2.0s` default interval), immediate lock release before sleeping, and multi-caller cadence enforcement in `tests/unit/test_throttle.py`
- [X] T012 [IMPL] Implement short-lived `fcntl.flock` slot-reservation throttler (`throttle.lock` in `WorkerConfig.state_dir`) in `src/nim_worker/throttle.py`

### Offline Mock Server & OpenAI-Compatible NIM Client (`mock_nim_server.py`, `client.py`)

- [X] T013 [P] [TEST] Build local `ThreadingHTTPServer` mock fixture supporting `/v1/models`, `/v1/chat/completions`, HTTP 429 with `Retry-After`, 5xx, timeout, malformed JSON, missing `usage`, HTTP 400 on `reasoning_effort`, and optional self-signed HTTPS in `tests/integration/mock_nim_server.py`
- [X] T014 [P] [TEST] Write failing unit tests for NIM HTTP client (`/v1/models`, `/v1/chat/completions`), `Retry-After` exponential backoff + jitter (max 3 retries), timeout enforcement, 1-time 400 fallback stripping `reasoning_effort`/`chat_template_kwargs`, and secret-masked error summaries in `tests/unit/test_client.py`
- [X] T015 [IMPL] Implement OpenAI-compatible NIM HTTP client (`urllib.request` + `ssl`) integrating `throttle.py` and `credentials.py` masker in `src/nim_worker/client.py`

### Usage Log (`usage_log.py`)

- [X] T016 [P] [TEST] Write failing unit tests for `UsageRecord` append-only JSONL writing, `usage` missing-field safety, and verification that API keys, prompts, and source code are never written in `tests/unit/test_usage_log.py`
- [X] T017 [IMPL] Implement atomic append-only `usage.jsonl` writer (`data-model.md`: `UsageRecord.timestamp`, `UsageRecord.interface`, `UsageRecord.operation`, `UsageRecord.model`, `UsageRecord.success`, `UsageRecord.retries`, `UsageRecord.http_status`, `UsageRecord.duration_ms`, `UsageRecord.prompt_tokens`, `UsageRecord.completion_tokens`) in `src/nim_worker/usage_log.py`

**Checkpoint**: Run `.venv/bin/pytest -q tests/unit/` — all foundational unit tests MUST pass offline.

---

## Phase 3: User Story 1 - 독립 코어 및 상태 점검 (`status`) (Priority: P1) 🎯 MVP

**Goal**: Provide `run_status` in `worker_core` to verify endpoint reachability, credential status/permissions, and `/v1/models` availability without exposing any API key.

**Independent Test**: Run `tests/integration/test_core_status.py` against `mock_nim_server.py` covering missing key, valid `0600` key, invalid `0644` key, unreachable endpoint, and zero secret leakage.

- [X] T018 [TEST] [US1] Write failing integration tests for `run_status` (missing key, valid `0600` key, `0644` rejection, endpoint failure, `/v1/models` count & sample, secret non-exposure) in `tests/integration/test_core_status.py`
- [X] T019 [IMPL] [US1] Implement `run_status` returning `StatusResult` (`data-model.md`: `StatusResult.ok`, `StatusResult.endpoint_reachable`, `StatusResult.auth_configured`, `StatusResult.key_file_mode`, `StatusResult.available_models_count`, `StatusResult.available_models_sample`) and logging `UsageRecord` in `src/nim_worker/core.py`

**Checkpoint**: User Story 1 (`status`) is independently functional and passing offline.

---

## Phase 4: User Story 2 - 파일 기반 직접 입출력 코드 생성 및 질의 (`ask`) (Priority: P1)

**Goal**: Provide `run_ask` in `worker_core` to read `context_files` safely, call NIM, strip single code fences, write directly to `output_path`, and return only a compact summary + token stats.

**Independent Test**: Run `tests/integration/test_core_ask.py` verifying direct file I/O (`content: null` when `output_path` set), `content` returned when `output_path` omitted, unset-model fast failure, sensitive file/symlink rejection, and `repo_root` escape rejection.

- [X] T020 [TEST] [US2] Write failing integration tests for `run_ask` (unset model rejection, `output_path` direct write with `content=None`, omitted `output_path` returning `content`, single code-fence removal, `.env`/`.key`/symlink sensitive blocking, `repo_root` escape blocking) in `tests/integration/test_core_ask.py`
- [X] T021 [IMPL] [US2] Implement `run_ask` returning `AskResult` (`data-model.md`: `AskResult.ok`, `AskResult.model`, `AskResult.output_path`, `AskResult.content`, `AskResult.summary`, `AskResult.prompt_tokens`, `AskResult.completion_tokens`, `AskResult.duration_ms`, `AskResult.retries`) in `src/nim_worker/core.py`

**Checkpoint**: User Stories 1 and 2 are independently functional and passing offline.

---

## Phase 5: User Story 3 - 자율 TDD Green 루프 실행 (`tdd-green`) (Priority: P1)

**Goal**: Provide `run_tdd_green` in `worker_core` to run up to 3 generate -> test (`shell=False`, 120s timeout) -> tail-error feedback iterations, plus multi-process concurrency verification.

**Independent Test**: Run `tests/integration/test_core_tdd_green.py` and `tests/integration/test_concurrency.py` verifying 1-pass, 2nd-try pass, >3-try failure summary (`last_error_tail`), `target_file`-scoped `git diff --stat` / untracked line count, command whitelist enforcement, and multi-process slot throttling.

- [X] T022 [P] [TEST] [US3] Write failing integration tests for `run_tdd_green` (first-try pass, fail-then-pass on 2nd iteration, >3 iterations failure returning `last_error_tail`, `target_file`-scoped `git diff --stat` & untracked new-file line count, whitelisted command & timeout enforcement) in `tests/integration/test_core_tdd_green.py`
- [X] T023 [P] [TEST] [US3] Write failing multi-process concurrency integration tests verifying `fcntl.flock` slot reservation enforces `min_interval_seconds` without holding the lock across HTTP I/O in `tests/integration/test_concurrency.py`
- [X] T024 [IMPL] [US3] Implement `run_tdd_green` returning `TddGreenResult` (`data-model.md`: `TddGreenResult.passed`, `TddGreenResult.target_file`, `TddGreenResult.iterations`, `TddGreenResult.http_retries`, `TddGreenResult.diff_stat`, `TddGreenResult.last_error_tail`, `TddGreenResult.prompt_tokens`, `TddGreenResult.completion_tokens`, `TddGreenResult.duration_ms`) in `src/nim_worker/core.py`

**Checkpoint**: All P1 core capabilities (`status`, `ask`, `tdd-green`, concurrency) pass 100% offline.

---

## Phase 6: User Story 4 - 단독 stdio MCP 서버 및 AGY Skill 이중 인터페이스 (Priority: P2)

**Goal**: Expose `worker_core` identically via stdio MCP server (`nim_status`, `nim_ask`, `nim_tdd_green`) and AGY Skill CLI (`status`, `ask`, `tdd-green`), plus safe backup & merge for `~/.gemini/config/mcp_config.json`.

**Independent Test**: Run `tests/contract/test_mcp_skill_parity.py` and `tests/unit/test_mcp_register.py` verifying identical JSON schemas, security rejections, `usage.jsonl` entries, zero `stdout` pollution in MCP stdio mode, and safe `mcp_config.json` merge/backup/empty-init/corrupt-abort.

- [X] T025 [P] [TEST] [US4] Write failing unit tests for `mcp_register` (missing file creation, empty 0-byte file backup + init, existing other MCP servers preserved without key plaintext, corrupted non-empty JSON safe abort) in `tests/unit/test_mcp_register.py`
- [X] T026 [IMPL] [US4] Implement non-destructive `mcp_config.json` backup & merge helper (with `--dry-run` preview) in `src/nim_worker/mcp_register.py`
- [X] T027 [P] [TEST] [US4] Write failing contract tests verifying MCP tools (`nim_status`, `nim_ask`, `nim_tdd_green`) and Skill CLI (`status`, `ask`, `tdd-green`) return identical JSON schemas, identical security rejections, identical `usage.jsonl` records, and zero non-JSON-RPC `stdout` output in `tests/contract/test_mcp_skill_parity.py`
- [X] T028 [IMPL] [US4] Implement stdio MCP server (`nim_status`, `nim_ask`, `nim_tdd_green`, v1/v2 SDK shim, `stderr`-only logging) in `src/nim_worker/mcp_server.py`
- [X] T029 [IMPL] [US4] Implement AGY Skill CLI wrapper (`status`, `ask`, `tdd-green`) delegating to `nim_worker.core` in `.agents/skills/nim-worker/scripts/nim_worker.py`
- [X] T030 [P] [IMPL] [US4] Author `.agents/skills/nim-worker/SKILL.md` with YAML frontmatter (`name: nim-worker`, `description`) enforcing `scripts/nim_worker.py` usage, no direct `NVIDIA_API_KEY`/`api_key` reading, diff-only context, and no-bypass failure reporting

**Checkpoint**: Full offline parity between MCP server and AGY Skill CLI passes 100%.

---

## Phase 7: User Story 5 (Offline) - 타 프로젝트 재사용 템플릿 세트 (Priority: P3)

**Goal**: Provide reusable `GEMINI.md`, `constitution.md` TDD clause, and Git `pre-commit` hook templates, and verify `pre-commit` blocks commits when tests fail.

**Independent Test**: Run `tests/integration/test_templates_and_hook.py` in a temporary Git repo verifying template presence/required clauses and that `pre-commit.template` blocks commit on failing tests and allows commit on passing tests.

- [X] T031 [TEST] [US5] Write failing integration test verifying `templates/` files exist with required rules and `pre-commit.template` blocks `git commit` on failing tests and passes on green tests in `tests/integration/test_templates_and_hook.py`
- [X] T032 [P] [IMPL] [US5] Create reusable `GEMINI.md` frontier/worker workflow template in `templates/GEMINI.md.template`
- [X] T033 [P] [IMPL] [US5] Create reusable `constitution.md` TDD clause template in `templates/constitution-tdd.md.template`
- [X] T034 [P] [IMPL] [US5] Create Git `pre-commit` hook template running configured test command in `templates/pre-commit.template`

**Checkpoint**: Run full offline test suite `.venv/bin/pytest -q` — ALL unit, integration, concurrency, contract, and template tests MUST pass with zero occurrences of any mock API key in outputs or logs.

---

## ⛔ APPROVAL CHECKPOINT (Constitution Principle IV)

**STOP BEFORE PROCEEDING TO PHASE 8**:
Present to the user:
1. Full offline `.venv/bin/pytest -q` pass summary.
2. Dry-run diff/preview of `~/.gemini/config/mcp_config.json` (backing up the existing 0-byte file, adding only `"nim-worker"` with no plaintext API key).
3. Target external endpoint (`https://integrate.api.nvidia.com/v1`) and dummy smoke-test file list.

**Wait for explicit user approval before executing any task in Phase 8.**

---

## Phase 8: Approval-Gated Global Registration & Live NIM Smoke Validation

**Purpose**: Apply approved MCP config registration and run live NVIDIA NIM smoke tests.

- [X] T035 Execute `mcp_register` (after explicit user approval) to back up `~/.gemini/config/mcp_config.json` and merge `"nim-worker"` entry, then verify with `agy mcp list`
- [X] T036 Run live `status` (`GET /v1/models`) to verify `~/.config/nim-worker/api_key` (`0600`) and select a verified coding model ID for `~/.config/nim-worker/config.json`
- [X] T037 Run live dummy TDD smoke tasks (2–3 small tasks) through both MCP (`nim_tdd_green`) and Skill CLI (`tdd-green`), recording pass/fail, latency, token usage, and any HTTP 429 events
- [X] T038 Verify live sensitive-file rejection with dummy `.env.test` and verify `pre-commit` hook blocks commit on failing test in an isolated temp git repo
- [X] T039 Run final offline regression suite `.venv/bin/pytest -q` and confirm zero secret leakage across `usage.jsonl`, `stdout`, and `stderr`

---

## Dependencies & Execution Order

- **Phase 1 (Setup)** -> **Phase 2 (Foundational)** -> **Phase 3 (US1)** -> **Phase 4 (US2)** -> **Phase 5 (US3)** -> **Phase 6 (US4)** -> **Phase 7 (US5 Offline)** -> **⛔ APPROVAL CHECKPOINT** -> **Phase 8 (Live)**.
- Within every module/story: `[TEST]` MUST be written and confirmed failing (Red) BEFORE `[IMPL]`.
- Parallelizable `[P]` tasks operate on independent test/module files once their phase prerequisites are satisfied.

## Implementation Strategy

1. **MVP (Offline Core + US1–US3)**: Complete Phases 1–5 to achieve a fully tested, offline-verified `worker_core` (`status`, `ask`, `tdd-green`, concurrency, security).
2. **Dual Interfaces & Templates (US4–US5 Offline)**: Complete Phases 6–7 to deliver stdio MCP, AGY Skill, safe `mcp_register`, and reusable templates.
3. **Approval-Gated Rollout (Phase 8)**: Obtain user approval at the checkpoint, register MCP globally, and complete live NIM smoke verification.
