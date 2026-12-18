# Tasks: 프론티어 단독 vs 프론티어+워커 에이전트 토큰 절감 효과 검증 (`006-token-savings-eval`)

**Input**: Design documents from `/specs/006-token-savings-eval/`
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/token-audit-contract.md`, `quickstart.md`
**Constitution Gates**: I (TDD 필수 — `[TEST]` Red → `[IMPL]` Green), II (오프라인 모의 검증 우선), IV (비파괴·승인 원칙 — `agy --print` 실측 전 승인 게이트), V (API 키·비밀 보호)

---

## Phase 1: Foundational — Offline Deterministic Token Analyzer (TDD)

**Purpose**: Build and verify `scripts/token_audit.py` completely offline using TDD so all 3 tiers × 4 scenarios can be reproducibly audited without network/API calls.

- [X] T001 [TEST] Create failing unit tests in `tests/unit/test_token_audit.py` covering `estimate_tokens`, `simulate_arms` (`BenchmarkTaskTier` → `ArmTokenMetrics` for `frontier_only`, `frontier_plus_worker`, `worker_plus_reread`, `worker_fail_escalation`), `compare_savings` (`SavingsComparison` fields including `input_savings_pct`, `output_savings_pct`, `total_savings_pct`, `weighted_cost_savings_pct`, `break_even_reached`), MCP `schema_overhead_tokens`, and CLI `--case04-dir` JSON output, and verify Red failure with `.venv/bin/pytest -q tests/unit/test_token_audit.py`
- [X] T002 [IMPL] Implement `scripts/token_audit.py` conforming to `contracts/token-audit-contract.md` and `data-model.md` constrained fields: `BenchmarkTaskTier` (`BenchmarkTaskTier.tier` in `small|long_code|large_context`, `BenchmarkTaskTier.spec_tokens >= 1`, `BenchmarkTaskTier.context_tokens >= 0`, `BenchmarkTaskTier.test_tokens >= 1`, `BenchmarkTaskTier.code_tokens >= 1`, `BenchmarkTaskTier.error_tail_tokens >= 0`), `ArmTokenMetrics` (`ArmTokenMetrics.arm` in `frontier_only|frontier_plus_worker|worker_plus_reread|worker_fail_escalation`, `ArmTokenMetrics.turns >= 1`, `ArmTokenMetrics.schema_overhead_tokens >= 0`, `ArmTokenMetrics.frontier_input_tokens`, `ArmTokenMetrics.frontier_output_tokens`, `ArmTokenMetrics.frontier_total_tokens`, `ArmTokenMetrics.worker_total_tokens`), `SavingsComparison` (`SavingsComparison.tier`, `SavingsComparison.scenario` in `pass_1|pass_2_fix|fail_3_escalation|reread_antipattern`, `SavingsComparison.input_savings_pct`, `SavingsComparison.output_savings_pct`, `SavingsComparison.total_savings_pct`, `SavingsComparison.weighted_cost_savings_pct` with 4x output-to-input weight, `SavingsComparison.break_even_reached`, `SavingsComparison.verdict`), plus `estimate_tokens(text)`, `simulate_arms(task, iterations=1, schema_overhead_per_turn=350, base_system_tokens=1500)`, `compare_savings(a, b, tier, scenario)`, and `--case04-dir` CLI entrypoint
- [X] T003 Verify Green by running `.venv/bin/pytest -q tests/unit/test_token_audit.py` and full offline regression suite `.venv/bin/pytest -q`

**Checkpoint**: `scripts/token_audit.py` is tested and 100% passing offline with zero API calls.

---

## Phase 2: User Story 1 & 2 — Offline Deterministic A/B Audit on `case-04` Artifacts (Priority: P1) 🎯 MVP

**Goal**: Measure frontier Input/Output/Total tokens, MCP tool schema overhead, worker tokens, weighted cost savings (4x output/input), and break-even point across 3 complexity tiers (`small`, `long_code`, `large_context`) × 4 scenarios (`pass_1`, `pass_2_fix`, `fail_3_escalation`, `reread_antipattern`) using real `case-04` generated code.

**Independent Test**: Running `.venv/bin/python scripts/token_audit.py --case04-dir /Users/dev/DEV/nim-pilot-app/case-04-deep-eval/deep/qwen4/non_reasoning` emits valid JSON with all 12 tier×scenario `SavingsComparison` rows and deterministic break-even verdicts.

- [X] T004 [US1] [US2] Run `.venv/bin/python scripts/token_audit.py --case04-dir /Users/dev/DEV/nim-pilot-app/case-04-deep-eval/deep/qwen4/non_reasoning` and save structured audit output to `/Users/dev/DEV/nim-pilot-app/case-05-token-ab/offline_audit.json` covering 3 tiers (`small` `task_lru.py`, `long_code` `order_engine.py`, `large_context` `billing_service.py` + `ctx_01..04`) × 4 scenarios (`pass_1`, `pass_2_fix`, `fail_3_escalation`, `reread_antipattern`)

**Checkpoint**: Offline A/B matrix and break-even analysis complete and reproducible.

---

## ⛔ APPROVAL CHECKPOINT (Constitution Principle IV)

> **STOP BEFORE PHASE 3**: Running live `agy --print --output-format json` A/B sessions consumes real frontier agent quota and NVIDIA NIM worker calls. Present the offline audit summary and exact live experiment plan (`/Users/dev/DEV/nim-pilot-app/case-05-token-ab/`) to the user and obtain explicit approval before executing `T005`.

---

## Phase 3: User Story 1 & 2 — Live `agy --print` A/B Cross-Validation (Priority: P1)

**Goal**: Cross-validate the offline deterministic model with real `agy --print --output-format json` paired A/B runs (Arm A Frontier-Only vs Arm B Frontier + `nim-worker`).

**Independent Test**: Both Arm A and Arm B pass the target unit tests inside isolated directories under `/Users/dev/DEV/nim-pilot-app/case-05-token-ab/`, and parsed `agy --print --output-format json` telemetry records real input/output/total tokens and wall-clock latency.

- [X] T005 [US1] [US2] First empirically verify `agy --print --output-format json` output schema (Constitution III), then prepare isolated paired workspaces (`arm_a_small`, `arm_b_small`, `arm_a_long`, `arm_b_long`) under `/Users/dev/DEV/nim-pilot-app/case-05-token-ab/`, execute `agy --print --output-format json` for Arm A (frontier-only) and Arm B (frontier + `nim_tdd_green` delegation), verify tests pass in each arm, extract token/duration telemetry from JSON output (with explicit fallback to session transcript/byte-calibrated estimator if token fields are omitted by CLI), and save raw JSON logs and parsed telemetry summary to `/Users/dev/DEV/nim-pilot-app/case-05-token-ab/live_ab_results.json`

**Checkpoint**: Live A/B cross-validation telemetry captured and verified against unit tests.

---

## Phase 4: User Story 3 — Decision Guide, Report & Secret Hygiene Audit (Priority: P2)

**Goal**: Produce the final `token-savings-report.md` combining offline 3×4 matrix, live `agy --print` cross-validation, break-even analysis, escalation/re-read risk quantification, and practical routing guide, while guaranteeing 0 secret leaks and full test suite pass.

**Independent Test**: `specs/006-token-savings-eval/token-savings-report.md` contains all 4 required sections from `contracts/token-audit-contract.md`, regex secret scan returns 0 matches, and `.venv/bin/pytest -q` passes 100%.

- [X] T006 [US3] Write `specs/006-token-savings-eval/token-savings-report.md` with: (1) Offline A/B Comparison Table (3 Tiers × 4 Scenarios), (2) Live `agy --print --output-format json` A/B Validation Results, (3) Break-Even Point, Weighted Output-Token Savings (4x), Prompt Caching Sensitivity Analysis (uncached vs 80% cached input discount), MCP Schema Overhead, and Escalation/Re-Read Risk Analysis, and (4) Practical Routing Matrix (When to Delegate vs. Frontier-Only)
- [X] T007 [US3] Verify zero secret leakage (`nvapi-`, raw API key) and zero local user absolute paths (`/Users/dev/`) in `specs/006-token-savings-eval/token-savings-report.md` (plus secret scan of `~/.local/state/nim-worker/usage.jsonl`), and run full offline regression suite `.venv/bin/pytest -q`

---

## Dependencies & Execution Order

- **Phase 1 (`T001` → `T002` → `T003`)**: Strict TDD sequence (`[TEST]` Red → `[IMPL]` Green → regression). Blocks Phase 2.
- **Phase 2 (`T004`)**: Depends on `T003`. Produces deterministic offline MVP results.
- **⛔ Approval Gate**: Required between `T004` and `T005`.
- **Phase 3 (`T005`)**: Depends on explicit user approval + `T004`.
- **Phase 4 (`T006` → `T007`)**: Depends on `T004` and `T005` (or `T004` alone if user chooses to skip live `agy --print`).

## Implementation Strategy

- **MVP Scope**: Phases 1–2 (`T001`–`T004`) deliver a fully tested, deterministic offline token-savings audit on real `case-04` artifacts with zero external quota spend.
- **Full Validation**: Phase 3 (`T005`, approval-gated) adds real `agy --print --output-format json` A/B telemetry, and Phase 4 (`T006`–`T007`) synthesizes the final report and routing guide.
