# Tasks: 실측 역전 결과·교안 반영 및 코드 비노출 한계 검증 공개

**Input**: Design documents from `/specs/010-board-ab-and-privacy-reality/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/doc-hygiene-contract.md`, `quickstart.md`

**Tests**: 헌법 원칙 I(TDD 필수)에 따라 문서 수정 전 `tests/unit/test_release_docs.py` 실패 테스트(Red)를 먼저 작성하고 확인한다.

**Organization**: User Story 우선순위(P1 → P2) 순으로 구성하며, 각 스토리는 독립 검증 가능하다.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 서로 다른 파일이며 선행 태스크와 충돌 없이 병렬 실행 가능
- **[Story]**: `spec.md` 사용자 스토리 매핑 (`US1`, `US2`, `US3`, `US4`)

---

## Phase 1: Setup (Shared Prerequisites)

**Purpose**: 변경 대상 문서·테스트 기준선 확인

- [X] T001 Run baseline `.venv/bin/pytest -q tests/unit/test_release_docs.py` and confirm current docs state before editing

---

## Phase 2: Foundational (TDD Red Test Gate)

**Purpose**: 헌법 I·II 및 `contracts/doc-hygiene-contract.md`에 따라 검증 테스트를 먼저 작성해 실패(Red)를 확인한다.

**⚠️ CRITICAL**: 모든 문서 편집 태스크(Phase 3+)는 T002 실패 확인 이후 진행한다.

- [X] T002 [TEST] Extend `tests/unit/test_release_docs.py` to enforce (1) existence and required metrics of `docs/BOARD_AB_AND_PRIVACY_REALITY.md` (`data-model.md` `BenchmarkCase.case_id`, `BenchmarkCase.arm_a_solo`, `BenchmarkCase.arm_b_worker`, `BenchmarkCase.weighted_cost` including Gemini 4 `0.05×` reference `+13.04%`, `BenchmarkCase.limitations`), (2) privacy boundary assertions (`data-model.md` `PrivacyBoundaryMatrix.actual_guarantee`, `PrivacyBoundaryMatrix.exposure_vectors` incl. `ASI03`/`ASI06`, `PrivacyBoundaryMatrix.alternatives`), (3) classroom checklist & escalation rule in `docs/CLASSROOM_LAB_GUIDE.md` (`data-model.md` `DelegationChecklist.decision`, `DelegationChecklist.escalation`), (4) forbidden literal phrases (`완전 사내`, `완전 로컬`, `클라우드 전송 0바이트로 동일`) AND regexes (`zero[\s-]+cloud[\s-]+leakage`, `(클라우드|외부)\s*(코드\s*)?전송\s*\*{0,2}0바이트\*{0,2}`, `코드\s*외부\s*비노출`) uniformly across all 8 canonical files (per `contracts/doc-hygiene-contract.md` false-positive prevention), (5) zero leaks (`/Users/dev/`, `nvapi-`, `gsk_`, `192.168.0.175`), and (6) valid relative markdown links across the 8 canonical files listed in `contracts/doc-hygiene-contract.md` Section 1
- [X] T003 Confirm Red state by running `.venv/bin/pytest -q tests/unit/test_release_docs.py` and verifying expected failures before editing any docs

**Checkpoint**: TDD Red gate verified — documentation updates may now proceed.

---

## Phase 3: User Story 1 - 실측 A/B 결과의 투명한 문서화 (Priority: P1) 🎯 MVP

**Goal**: `case-06-batch-ab`와 `case-07-board-ab`의 실측 수치·역전 원인·방법론적 한계를 정본 문서와 기존 보고서·`README.md`에 정확히 반영한다.

**Independent Test**: `docs/BOARD_AB_AND_PRIVACY_REALITY.md`에서 두 실험의 모든 지표(`40.72s` vs `403.74s`, `25,671` vs `60,911`, `505` vs `963`, `-31.68%` vs `+13.59% ~ +24.10%`)와 `n=1` 한계가 일관되게 확인된다.

- [X] T004 [US1] *(shared SSOT for US1+US2)* Create canonical SSOT document `docs/BOARD_AB_AND_PRIVACY_REALITY.md` containing full `case-06-batch-ab` vs `case-07-board-ab` comparison table (incl. Gemini 4 `1/0.05/5` ref `+13.04%` & `2027-01-12` `1.25×` cache-write note), per-file line counts, root cause analysis (sequential `nim_ask` round-trips, request-start 5-minute prompt cache TTL breach at `403.74s`, `+137.3%` uncached input spike, `963` vs `505` line verbosity), methodological limitations (`n=1`, non-public subscription formula, worker cost/latency separate, single-model & `nim_ask` selection bias), and **User Story 2** privacy reality & value reassessment sections (4th vector: OWASP Agentic 2026 `ASI03`/`ASI06` KV/prompt cache retention; 2026 enterprise execution+inference egress-block blueprint; avoiding verbatim forbidden phrases in debunking prose per `contracts/doc-hygiene-contract.md`) (`data-model.md` `BenchmarkCase`, `PrivacyBoundaryMatrix`)
- [X] T005 [P] [US1] Update `docs/FINAL_PROJECT_REPORT.md` to add concise `case-07-board-ab` vs `case-06-batch-ab` summary with link to `docs/BOARD_AB_AND_PRIVACY_REALITY.md` and correct cloud-leakage phrasing per `contracts/doc-hygiene-contract.md`
- [X] T006 [P] [US1] Update `specs/007-worker-token-efficiency/efficiency-benchmark-report.md` to add `case-07-board-ab` reversal cross-reference link and correct `완전 로컬`/`완전 사내`/`외부 전송 0바이트` wording per `contracts/doc-hygiene-contract.md`
- [X] T007 [P] [US1] Update `README.md` top summary & benchmark table to display honest contrast (`case-06-batch-ab` `-31.68%` vs `case-07-board-ab` `+13.59% ~ +24.10%`, `9.9×` slower), one-line privacy boundary disclaimer, and link to `docs/BOARD_AB_AND_PRIVACY_REALITY.md` while fixing `완전 사내` wording

**Checkpoint**: US1 & US2 canonical doc, reports, and README are aligned with zero contradictions.

---

## Phase 4: User Story 2 - 코드 비노출 한계 검증 및 과장 표현 정정 (Priority: P1)

**Goal**: 규칙 템플릿과 치트시트에 남아 있는 오해 소지 문구를 “워커 생성 트래픽 0바이트(프론티어·테스트·명세는 별도)” 범위로 최소 정정한다.

**Independent Test**: `contracts/doc-hygiene-contract.md`의 금지 문구 4종이 모든 대상 파일에서 0건 검출된다.

- [X] T008 [P] [US2] Minimally update ONLY the 2 misleading privacy phrases in `docs/CLASSROOM_QUICKSTART.md` (`코드 외부 비노출`, `외부 코드 전송 0바이트`) while preserving structure and all commands
- [X] T009 [P] [US2] Replace `zero-cloud-leakage` phrasing in `templates/GEMINI.md.template` with accurate worker-only traffic wording (`worker-only local/LAN traffic; frontier/tests/specs separate`)
- [X] T010 [P] [US2] Replace `zero cloud leakage` phrasing in `.agents/skills/nim-worker/SKILL.md` with accurate worker-only traffic wording (`worker-only local/LAN traffic; frontier/tests/specs separate`)

**Checkpoint**: All misleading absolute privacy claims across docs, quickstart, template, and skill are corrected.

---

## Phase 5: User Story 3 - 교안(`CLASSROOM_LAB_GUIDE`) 업데이트 (Priority: P2)

**Goal**: 훈련생이 “언제 위임하고 언제 단독 처리할지”와 “로컬 워커 보안 신화 vs 현실”을 실습 흐름 안에서 판정할 수 있도록 교안을 보강한다.

**Independent Test**: `docs/CLASSROOM_LAB_GUIDE.md`에 `case-06` vs `case-07` 사례 연구, 위임 판정 체크리스트(`data-model.md` `DelegationChecklist`), 보안 경계 토론 항목, 정본 링크가 포함되어 있다.

- [X] T011 [US3] Update `docs/CLASSROOM_LAB_GUIDE.md` to (1) correct `코드 외부 비노출` / `클라우드 전송 0바이트` wording, (2) add a concise teaching module covering `case-07-board-ab` cost-reversal case study vs `case-06-batch-ab`, (3) add a 4-item `DelegationChecklist` (`coupling`, `scale`, `ttl_budget`, `sensitivity` → `Frontier Solo` / `nim_tdd_batch` / `Air-gapped / Local-only Agent`) plus failure/timeout escalation rule (`data-model.md` `DelegationChecklist.decision`, `DelegationChecklist.escalation`), and (4) link to `./BOARD_AB_AND_PRIVACY_REALITY.md`

**Checkpoint**: Classroom lab guide covers both cost reversal and privacy reality clearly.

---

## Phase 6: User Story 4 - 위생 검증 및 GitHub `main` 발행 (Priority: P2)

**Goal**: 오프라인 검증 테스트·교차 grep·`CLASSROOM_QUICKSTART.md` diff 확인을 모두 통과한 뒤 `main` 브랜치에 커밋·푸시한다.

**Independent Test**: `pytest` 전체 통과, 금지 문구 grep 0건, `git status` clean, `origin/main` 푸시 완료.

- [X] T012 [US4] Run `.venv/bin/pytest -q tests/unit/test_release_docs.py` (Green) and full offline suite `.venv/bin/pytest -q` (zero regressions)
- [X] T013 [US4] Run the broader forbidden-phrase regex `grep` per `quickstart.md` Step 4 across `README.md`, `docs/`, `templates/`, `.agents/skills/nim-worker/SKILL.md`, and `specs/007-worker-token-efficiency/efficiency-benchmark-report.md`, and `git diff docs/CLASSROOM_QUICKSTART.md` confirming only 2 privacy lines changed and 0 forbidden phrases remain
- [X] T014 [US4] Stage, commit, and push changes to `origin/main` (keeping existing `v1.0.0` release tag unchanged) and verify `git status` is clean

---

## Dependencies & Execution Order

- **T001 → T002 → T003** (TDD Red first)
- **T004** (SSOT doc) can run alongside **T005, T006, T007, T008, T009, T010, T011** once T003 confirms Red (different files; zero edit conflicts)
- **T012 → T013 → T014** (verify Green, hygiene audit, commit & push)

## Parallel Opportunities

- After T003: `T004`–`T011` touch **8 distinct files** and can be executed in parallel batches.

## Implementation Strategy

- **MVP (US1 + US2)**: T001–T010 delivers the canonical report, honest privacy boundary, and clean wording across all existing docs and templates.
- **Full Delivery (US3 + US4)**: T011–T014 completes the classroom guide update, automated verification, and GitHub `main` publication.
