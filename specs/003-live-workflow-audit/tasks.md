---

description: "Actionable, TDD-first task list for live workflow & multi-model audit"
---

# Tasks: 실전 프로젝트 기반 MCP·Skill 및 Spec Kit 워크플로우 검증·한계 감사 (`003-live-workflow-audit`)

**Input**: Design documents from `/specs/003-live-workflow-audit/`
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/audit-and-quality-contract.md`, `quickstart.md`

**Tests**: **MANDATORY (Constitution Principle I — TDD 필수)**. `scripts/audit_quality.py` MUST be preceded by failing unit tests (`T001`) before implementation (`T002`).

## Format: `[ID] [P?] [Story?] Description`

---

## Phase 1: Offline Quality Judge (TDD Red → Green)

- [X] T001 [TEST] Write failing unit tests in `tests/unit/test_audit_quality.py` verifying AST syntax check, type-hint detection, docstring detection, leftover markdown fence detection, dangerous call detection (`eval`/`exec`/`shell=True`), and `0..100` scoring
- [X] T002 [IMPL] Implement deterministic static quality judge in `scripts/audit_quality.py` (`contracts/audit-and-quality-contract.md`: 5 checks × 20 points = `0..100`, `ModelBenchmarkEntry.static_quality_score` per `data-model.md`)
- [X] T003 Run `.venv/bin/pytest -q tests/unit/test_audit_quality.py` to confirm Phase 1 passes offline

---

## ⛔ APPROVAL CHECKPOINT (Constitution Principle IV)

**STOP BEFORE PROCEEDING TO PHASE 2**:
Present to the user:
1. Phase 1 offline test pass summary.
2. Exact pilot directories to be created under `/Users/dev/DEV/nim-pilot-app/` (`case-01-speckit-tdd`, `case-02-model-benchmark`, `case-03-exception-stress`).
3. Live NVIDIA NIM API calls planned (`z-ai/glm-5.3-flash`, `nvidia/nemotron-3-ultra-550b-a55b`, `qwen/qwen4-35b-a3b`, plus fallback candidates from `/v1/models` only if all 3 fail).

**Wait for explicit user approval before executing Phases 2–5.**

---

## Phase 2: User Story 1 — `case-01-speckit-tdd` (Spec Kit + MCP & Skill End-to-End)

- [X] T004 [US1] Initialize `/Users/dev/DEV/nim-pilot-app/case-01-speckit-tdd` (`PilotProject.case_id`, `PilotProject.root_dir` per `data-model.md`) using `scripts/init-project.sh --init-git --test-cmd "pytest -q" --non-interactive`
- [X] T005 [US1] Create Spec Kit artifacts (`spec.md`, `plan.md`, `tasks.md`) and failing `[TEST]` files in `case-01-speckit-tdd`, then execute 1 module via MCP `nim_tdd_green` and 1 module via Skill CLI (`nim_worker.py ask` + `tdd-green`), verifying `pre-commit` passes on commit

---

## Phase 3: User Story 2 / FR-004 — `case-02-model-benchmark` (3-Model Comparison + Quality Judge)

- [X] T006 [US2] Initialize `/Users/dev/DEV/nim-pilot-app/case-02-model-benchmark` using `scripts/init-project.sh` and author shared simple + intermediate anti-gaming TDD test suites (multiple edge-case assertions) across per-model subdirectories (`glm/`, `nemotron/`, `qwen4/`)
- [X] T007 [US2] Run identical simple + intermediate TDD tasks across `z-ai/glm-5.3-flash`, `nvidia/nemotron-3-ultra-550b-a55b`, and `qwen/qwen4-35b-a3b` in isolated per-model subdirectories (`glm/`, `nemotron/`, `qwen4/`, plus 1–2 `/v1/models` fallback candidates if all 3 fail), recording `ModelBenchmarkEntry` (`passed`, `iterations`, `duration_ms`, `prompt_tokens`, `completion_tokens`, `http_429_count`, `empty_content_hit`, `static_quality_score` via `scripts/audit_quality.py`, and blinded `frontier_review_grade` via anonymized `git diff` per `data-model.md`)

---

## Phase 4: User Story 2 / FR-005 — `case-03-exception-stress` (6 Exception & Limit Scenarios)

- [X] T008 [US2] Initialize `/Users/dev/DEV/nim-pilot-app/case-03-exception-stress` and execute all 6 exception scenarios: (1) self-healing on 2nd/3rd try, (2) >3-try failure tail, (3) unsupported `test_command` (`uv run pytest`) rejection, (4) `.env.test` & `repo_root` escape block, (5) multi-file dependency limitation check, (6) `pre-commit` hook block on failing test vs pass on green

---

## Phase 5: User Story 3 — Audit Report, Backlog & Zero-Secret Verification

- [X] T009 [US3] Compile `AuditFinding` entries (`id`, `category`, `severity`, `reproduction`, `observed`, `expected`, `recommendation` per `data-model.md`), `ModelBenchmarkEntry` comparison table separating `pass@1` vs `pass@3` and `empty_content_hit`, primary/excluded model recommendation, and prioritized backlog into `specs/003-live-workflow-audit/audit-report.md`
- [X] T010 Audit `~/.local/state/nim-worker/usage.jsonl` and `specs/003-live-workflow-audit/audit-report.md` for zero API key leakage, and run final offline regression `.venv/bin/pytest -q`
