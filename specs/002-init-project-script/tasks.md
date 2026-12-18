---

description: "Actionable, TDD-first dependency-ordered task list for scripts/init-project.sh"
---

# Tasks: 프로젝트 초기화 자동화 스크립트 (`scripts/init-project.sh`)

**Input**: Design documents from `/specs/002-init-project-script/`
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/cli-and-exit-codes.md`, `quickstart.md`

**Tests**: **MANDATORY (Constitution Principle I — TDD 필수)**. Every `[IMPL]` task MUST be preceded by its corresponding `[TEST]` task, and the `[TEST]` task MUST be confirmed failing (Red) before implementing.

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Maps to User Stories in `spec.md` (`[US1]`–`[US3]`)
- **`[TEST]` / `[IMPL]`**: Explicit TDD Red/Green phase tags

---

## Phase 1: Setup

- [X] T001 Create `scripts/` and `tests/e2e/` directories at repository root

---

## Phase 2: Foundational Helper (`scripts/init_helper.py` — Offline Unit TDD)

**Purpose**: Core path safety, literal template substitution, lossless merge-guide generation, idempotent marker-block append, and whitelist/secret-permission checks.

- [X] T002 [TEST] Write failing unit tests in `tests/unit/test_init_helper.py` covering `InitOptions.target_dir` forbidden paths (`/`, `$HOME`, `agy-nim-worker`, `~/.config/*`, `~/.gemini/*`), space/Korean path safety, literal template substitution with special chars (`/` `&` `;`), `.nim-worker-init/*.proposed` + `MERGE_GUIDE.md` generation, idempotent `# nim-worker:start`/`# nim-worker:end` marker append, `ALLOWED_RUNNERS` whitelist warning, and `0600`/`0644` key permission check with zero secret leakage
- [X] T003 [IMPL] Implement `scripts/init_helper.py` (`InitOptions` validation, `FileActionOutcome` handling, `SmokeCheckResult` helpers per `data-model.md`, literal `:-pytest -q` substitution in `pre-commit.template` + optional project settings block for `GEMINI.md`/`constitution.md`, deterministic overwrite of `.nim-worker-init/MERGE_GUIDE.md` with `difflib.unified_diff` so 2x runs never duplicate sections, `nim_worker.security.ALLOWED_RUNNERS` check, `stat` `0600` check)

**Checkpoint**: `.venv/bin/pytest -q tests/unit/test_init_helper.py` passes 100%.

---

## Phase 3: User Story 1 - 신규 프로젝트 원커맨드 안전 초기화 및 오프라인 스모크 (Priority: P1) 🎯 MVP

**Goal**: Provide `scripts/init-project.sh` supporting CLI parsing, `--help`, `--dry-run`, `--init-git`, `specify init` (warning + continue if missing), initial file generation, and offline smoke checks.

- [X] T004 [TEST] [US1] Write failing integration tests in `tests/integration/test_init_project.py` for `--help` exit `0`, `--dry-run` zero-mutation verification, clean temp-dir initialization (`GEMINI.md`, `.specify/memory/constitution.md`, `.git/hooks/pre-commit` `+x`, `.gitignore`), `specify` missing warning-and-continue, and offline smoke pass (API calls = 0)
- [X] T005 [IMPL] [US1] Implement core `scripts/init-project.sh` (`set -Eeuo pipefail`, `IFS=$'\n\t'`, `mktemp` + `trap`, separate `local` declarations from command substitutions so exit codes are never masked, CLI option parsing for `InitOptions.dry_run`/`InitOptions.init_git`/`InitOptions.skip_speckit`/`InitOptions.non_interactive` per `data-model.md`, TTY prompts / `--non-interactive` exit `1`, `--init-git`, `specify init` guard, template rendering via `scripts/init_helper.py`, offline smoke checks, summary report & exit codes `0`/`1`/`2` per `contracts/cli-and-exit-codes.md`) and `chmod +x scripts/init-project.sh`

---

## Phase 4: User Story 2 - 무손실·멱등 기존 파일 보존 및 충돌 병합 안내 (Priority: P1)

**Goal**: Guarantee zero-loss preservation of existing files, `core.hooksPath` & `pre-commit` chaining guidance, `--skill-mode copy|symlink|skip` (including broken symlink handling), and `--local-only` / `.gitignore` idempotency across repeated runs.

- [X] T006 [TEST] [US2] Extend `tests/integration/test_init_project.py` with failing tests for existing-file byte preservation (`GEMINI.md`, `constitution.md`, `.git/hooks/pre-commit`, `.gitignore`), `.nim-worker-init/*.proposed` + `MERGE_GUIDE.md` creation, `git config core.hooksPath` Husky-style detection, `--skill-mode copy|symlink|skip` + broken symlink preservation, `--local-only` `.git/info/exclude`, and 2x consecutive idempotency
- [X] T007 [IMPL] [US2] Implement lossless preservation, `core.hooksPath` detection distinguishing `--local` vs `--global` scopes, `pre-commit` chaining snippet, `InitOptions.skill_mode` (`copy`/`symlink`/`skip` + `worker_core` import check via `.venv/bin/python` with `PYTHONPATH` fallback per `data-model.md`), and `InitOptions.local_only` `.gitignore`/`.git/info/exclude` marker-block append in `scripts/init-project.sh`

---

## Phase 5: User Story 3 - 보안·호환성·스모크 및 E2E (Spec Kit + MCP `nim_tdd_green`) (Priority: P2)

**Goal**: Verify path/injection safety, `0644` key warning with zero secret exposure, stubbed `agy`/`specify` exit codes, `--live-smoke` opt-in behavior, and full E2E workflow in a newly initialized Spec Kit project using MCP `nim_tdd_green` against offline `MockNimServer`.

- [X] T008 [P] [TEST] [US3] Extend `tests/integration/test_init_project.py` with failing tests for forbidden `TARGET_DIR` rejections (exit `1`), space/Korean path handling, special-char `--test-cmd` + unsupported runner (`uv run pytest`) warning, `0644` fake `api_key` warning with zero secret leakage, stubbed `agy mcp list` present/missing/not-installed branches, and `--non-interactive` missing-arg exit `1`
- [X] T009 [P] [TEST] [US3] Write failing E2E & Acceptance tests in `tests/e2e/test_new_project_mcp_flow.py` creating a brand-new temp project -> running `scripts/init-project.sh` -> verifying Spec Kit structure & failing `[TEST]` (Red) -> invoking MCP `nim_tdd_green` (`nim_worker.mcp_server`) against offline `MockNimServer` -> verifying Green + `pre-commit` hook passes + zero secret leakage
- [X] T010 [IMPL] [US3] Finalize `InitOptions.live_smoke` opt-in execution (`SmokeCheckResult.live_status_ok` via `.venv/bin/python`, no rollback on failure per `data-model.md`), `agy mcp list` / conditional `py_compile` (only when `InitOptions.skill_mode` is `copy` or `symlink`, skipped for `skip`) / `worker_core` import smoke checks, and structured summary output in `scripts/init-project.sh`

---

## Phase 6: Polish, Syntax Check & Full Regression

- [X] T011 Run `bash -n scripts/init-project.sh` (and `shellcheck` if installed) plus temp-directory rehearsal (`--dry-run` then apply) without touching any external project or global config
- [X] T012 Run full offline test suite `.venv/bin/pytest -q` across all existing (`001`) and new (`002`) unit, integration, contract, and E2E tests

---

## Dependencies & Execution Order

- **Phase 1 (Setup)** -> **Phase 2 (`init_helper.py` TDD)** -> **Phase 3 (`US1` core `init-project.sh`)** -> **Phase 4 (`US2` preservation/hooks/skills/exclude)** -> **Phase 5 (`US3` security/smoke/E2E MCP flow)** -> **Phase 6 (Polish & Regression)**.
- Within every phase: `[TEST]` MUST fail (Red) before `[IMPL]` is written.
