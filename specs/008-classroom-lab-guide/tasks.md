# Tasks: 훈련생용 Spec Kit + 워커 실전 실습 안내서 (`008-classroom-lab-guide`)

**Input**: Design documents from `/specs/008-classroom-lab-guide/`
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/lab-guide-contract.md`, `quickstart.md`
**Constitution Gates**: I (TDD 필수 — `[TEST]` Red → `[IMPL]` Green), II (오프라인 검증), V (시크릿·로컬 경로·내부 IP 비노출)

---

## Phase 1: Verification Tests First (TDD Red)

- [X] T001 [TEST] [US1] [US2] [US3] Extend `tests/unit/test_release_docs.py` with failing tests verifying: `docs/CLASSROOM_LAB_GUIDE.md` exists and contains all required sections (`LabStage` flow from setup & `init-project.sh` through `/speckit-specify`..`/speckit-converge`, `WorkerInvocationPath` explaining automatic `/speckit-implement` MCP `nim_tdd_batch` delegation vs frontier solo vs manual `tdd-batch` fallback, `quality_gate` & `usage.jsonl` verification, Part 1 end-to-end mini-project + `tasks.md`/`tasks.json`/test snippets, Part 2 reusable generic prompt templates, Part 3 `team_gpu` switch & 5+ troubleshooting cases), `README.md` links to `docs/CLASSROOM_LAB_GUIDE.md`, relative links resolve, and zero `/Users/dev/`, `nvapi-`, `gsk_`, or hardcoded private LAN IP (`192.168.0.175`) leaks; confirm Red failure with `.venv/bin/pytest -q tests/unit/test_release_docs.py`

---

## Phase 2: Author `docs/CLASSROOM_LAB_GUIDE.md` & Link in `README.md` (TDD Green)

- [X] T002 [IMPL] [US1] [US2] [US3] Write `docs/CLASSROOM_LAB_GUIDE.md` satisfying `contracts/lab-guide-contract.md`, `data-model.md` (`LabStage`, `WorkerInvocationPath`), and `FR-001`–`FR-005` while leaving `docs/CLASSROOM_QUICKSTART.md` completely untouched:
  - Section 1: 사전 환경 구성(가상환경, `0600` 키, 3종 프로필, MCP 등록) + `init-project.sh` 새 프로젝트 초기화 + **새 프로젝트 전용 `pytest` 환경 준비(`uv venv .venv && uv pip install pytest`)**
  - Section 2: 핵심 원리 — `/speckit-implement` 실행 시 프론티어가 `GEMINI.md`·`SKILL.md`를 읽고 `[TEST]`(Red) 직접 작성 후 `150줄+`/배치 조건에서 자동으로 `nim_tdd_batch`를 호출하는 시퀀스 다이어그램 + **워커 위임을 확실히 유도하는 `/speckit-implement` 1줄 힌트** + 프론티어 단독 vs 자동 MCP vs 수동 CLI 폴백 분기표 + `quality_gate`·`usage.jsonl` 검증법
  - Section 3 (1부): 단일 관통 미니 프로젝트 실습(소규모 프론티어 단독 모듈 + `150줄+` 배치 위임 모듈 혼합, `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement` → `/speckit-converge` 실제 입력 프롬프트 + 기대 `tasks.md` + 수동 `tdd-batch`용 `tasks.json` 및 테스트 스니펫)
  - Section 4 (2부): 내 프로젝트(ML/DL/LLM/RAG 등) 적용용 범용 `/speckit-*` 프롬프트 템플릿
  - Section 5 (3부): `nim`/`groq`(GUI MCP vs 터미널 Skill CLI `GROQ_API_KEY` 전달 구분) → `team_gpu`(사내 LAN GPU, `reasoning_effort="none"`, 외부 전송 0바이트) 전환 실습 및 현장 트러블슈팅 6종
- [X] T003 [IMPL] [US3] Add `docs/CLASSROOM_LAB_GUIDE.md` link in `README.md` under Section 5 (`상세 문서`), verify `git diff docs/CLASSROOM_QUICKSTART.md` is empty, and confirm Green with `.venv/bin/pytest -q tests/unit/test_release_docs.py`

---

## Phase 3: Full Offline Regression Verification

- [X] T004 [US1] [US2] [US3] Run full offline test suite `.venv/bin/pytest -q` and confirm 100% pass with zero regressions

---

## Dependencies & Execution Order

- **T001 (`[TEST]` Red)** → **T002 (`docs/CLASSROOM_LAB_GUIDE.md`)** → **T003 (`README.md` link & `test_release_docs.py` Green)** → **T004 (full `.venv/bin/pytest -q`)**.
