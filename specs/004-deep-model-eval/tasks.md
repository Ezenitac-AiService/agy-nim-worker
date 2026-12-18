---

description: "Actionable, TDD-first task list for Stage 1 model screening & Stage 2 deep evaluation"
---

# Tasks: 다중 모델 1차 스크리닝(Top 5 선정) 및 긴 코드·대용량 컨텍스트 심층 평가 (`004-deep-model-eval`)

**Input**: Design documents from `/specs/004-deep-model-eval/`
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/deep-eval-contract.md`, `quickstart.md`

**Tests**: **MANDATORY (Constitution Principle I — TDD 필수)**. All `worker_core` / MCP / Skill CLI extensions MUST be preceded by failing `[TEST]` tasks (`T001`) before implementation (`T002`).

## Format: `[ID] [P?] [Story?] Description`

---

## Phase 1: Offline `worker_core` Extensions (TDD Red → Green)

- [X] T001 [TEST] Write failing tests in `tests/unit/test_client.py`, `tests/integration/test_core_tdd_green.py`, and `tests/contract/test_mcp_skill_parity.py` verifying `ChatResult.reasoning_fallback`, `run_tdd_green` optional `context_files` (with sensitive-file & `repo_root` escape blocking), optional `max_tokens`, and `reasoning_effort` <-> `enable_thinking` mapping (`"none"` -> `False`, `"high"` -> `True`, 400 fallback)
- [X] T002 [IMPL] Implement 2-stage HTTP 400 fallback (`reasoning_effort` stripped first, then `chat_template_kwargs` if still 400) + `ChatResult.reasoning_fallback` in `src/nim_worker/client.py`, `context_files`/`max_tokens`/`enable_thinking` mapping/`reasoning_fallback` in `src/nim_worker/core.py`, and expose them on `nim_tdd_green` in `src/nim_worker/mcp_server.py` and `tdd-green` in `.agents/skills/nim-worker/scripts/nim_worker.py` (`contracts/deep-eval-contract.md`)
- [X] T003 Run full offline regression `.venv/bin/pytest -q` to confirm Phase 1 passes 100% offline

---

## ⛔ APPROVAL CHECKPOINT (Constitution Principle IV)

**STOP BEFORE PROCEEDING TO PHASE 2**:
Present to the user:
1. Phase 1 offline `.venv/bin/pytest -q` pass summary.
2. Target directory `/Users/dev/DEV/nim-pilot-app/case-04-deep-eval/` (`screening/`, `deep/`).
3. Live NVIDIA NIM API plan: Stage 1 sequential screening (`GET /v1/models` filtered, `>= 2.5s` pacing, up to 3 `tdd-green` tries) -> Top 5 (including `qwen/qwen4-35b-a3b`, `z-ai/glm-5.3-flash`) -> Stage 2 deep evaluation (baseline, long-code `4096`/`8192`, large-context, reasoning vs non-reasoning).

**Wait for explicit user approval before executing Phases 2–4.**

---

## Phase 2: User Story 1 — Stage 1 Sequential Screening & Top 5 Selection

- [X] T004 [US1] Query `GET /v1/models`, filter out `nvidia/nemotron-3-ultra-550b-a55b` and non-chat models, and run sequential baseline `tdd-green` (`NIM_MIN_INTERVAL_SECONDS=2.5`, `NIM_TIMEOUT_SECONDS=30`, `max_tdd_iterations=3`) under `/Users/dev/DEV/nim-pilot-app/case-04-deep-eval/screening/<slug>/`, recording `ScreeningCandidate` (`model`, `filtered_reason`, `passed`, `iterations`, `duration_ms`, `static_quality_score`, `error`, `selected_top5` per `data-model.md`) without aborting on individual model errors
- [X] T005 [US1] Rank `ScreeningCandidate` results and finalize the Top 5 Stage 2 list (ensuring `qwen/qwen4-35b-a3b` and `z-ai/glm-5.3-flash` are included as baseline anchors)

---

## Phase 3: User Story 2 — Stage 2 Top 5 Deep Evaluation (Long-Code, Large-Context, Reasoning vs. Non-Reasoning)

- [X] T006 [US2] Initialize `/Users/dev/DEV/nim-pilot-app/case-04-deep-eval/deep/<slug>/reasoning/` and `non_reasoning/` for each Top 5 model with `DeepEvalTask` suites (`baseline_lru`, `long_order_engine` ~120+ lines, `large_ctx_billing` with ~10–15KB `context_files` placing critical rules in the **middle** file to test Lost-in-the-Middle recall per `data-model.md`)
- [X] T007 [US2] Execute Stage 2 tasks across all Top 5 models in isolated `reasoning/` (`reasoning_effort="high"`) and `non_reasoning/` (`reasoning_effort="none"`) directories (at `max_tokens=4096`, plus `8192` retry if `truncated_or_empty`), recording `DeepEvalResult` (`model`, `reasoning_mode`, `task_id`, `max_tokens`, `passed`, `iterations`, `duration_ms`, `prompt_tokens`, `completion_tokens`, `output_lines`, `truncated_or_empty`, `static_quality_score`, blinded `blind_review_grade` per `data-model.md`)

---

## Phase 4: User Story 3 — Deep Analysis Report, Role Matrix & Zero-Secret Verification

- [X] T008 [US3] Compile `specs/004-deep-model-eval/deep-eval-report.md` with Stage 1 screening table, Top 5 Stage 2 matrix (baseline/long-code/large-context & reasoning vs non-reasoning), and final role matrix (Primary, Secondary, Long-Context Specialist, Excluded)
- [X] T009 Audit `~/.local/state/nim-worker/usage.jsonl` and `specs/004-deep-model-eval/deep-eval-report.md` for zero API key leakage, and run final offline regression `.venv/bin/pytest -q`
