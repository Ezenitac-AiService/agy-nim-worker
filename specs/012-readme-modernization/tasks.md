# Tasks: GitHub 공식 가이드·Standard Readme 기반 `README.md` 개편 및 GFM·여백 정규화

**Input**: Design documents from `/specs/012-readme-modernization/`

**Tests**: 헌법 원칙 I(TDD 필수)에 따라 `tests/unit/test_release_docs.py` 실패 테스트(Red)를 먼저 추가·확인한다.

## Phase 1: Foundational (TDD Red Gate)

- [X] T001 [TEST] Extend `tests/unit/test_release_docs.py` to enforce (1) `README.md` badge rules (<=5 `style=flat`, clickable links, zero fake `actions/workflows/` CI badges, `Tests: pytest (offline)` static badge), (2) TOC anchor validity and exact 8-section Standard Readme order (`data-model.md` `ReadmeSectionOrder`), (3) GFM Korean `**` flanking-delimiter check across `README.md` + all 7 `docs/*.md`, and (4) `MD022` (heading blank line) / `MD031` (code-fence blank line) checks across `README.md` + all 7 `docs/*.md`
- [X] T002 Confirm Red state by running `.venv/bin/pytest -q tests/unit/test_release_docs.py`

## Phase 2: User Story 1 & 2 - `README.md` 전면 개편 (Priority: P1)

- [X] T003 [US1] Rewrite `README.md` following Standard Readme 8-section order (`배경 및 핵심 실측 결론` → `보안 및 프라이버시 경계` → `설치` → `사용법` → `역할 분담 및 디렉터리 구조` with `<details>` tree → `모델 및 백엔드 벤치마크` → `상세 문서` → `라이선스`), adding 5 `style=flat` clickable badges, TOC, `MCP` vs `Skill CLI` guidance, zero GFM `**` bugs, and clean block spacing per `FR-001`–`FR-009`

## Phase 3: User Story 3 - `docs/` 전체 GFM 한국어 `**` 및 여백 정규화 (Priority: P1)

- [X] T004 [P] [US3] Fix 5 GFM Korean `**` flanking-delimiter hits in `docs/BOARD_AB_AND_PRIVACY_REALITY.md`
- [X] T005 [P] [US3] Fix 2 GFM Korean `**` hits and tight heading/fence spacing in `docs/FINAL_PROJECT_REPORT.md`
- [X] T006 [P] [US3] Fix 1 GFM Korean `**` hit in `docs/PROJECT_OVERVIEW.md`
- [X] T007 [P] [US3] Fix 1 GFM Korean `**` hit in `docs/RAG_TOOLKIT_AB_REPORT.md`
- [X] T008 [P] [US3] Normalize tight code-fence spacing (`MD031`) in `docs/CLASSROOM_LAB_GUIDE.md`
- [X] T009 [P] [US3] Normalize tight heading/code-fence spacing (`MD022`/`MD031`) in `docs/CLASSROOM_QUICKSTART.md`
- [X] T010 [P] [US3] Normalize tight heading spacing (`MD022`) in `docs/VERIFICATION_AND_AUDIT.md`

## Phase 4: Verification & Publish

- [X] T011 Run `.venv/bin/pytest -q tests/unit/test_release_docs.py tests/unit/test_case08_fixture.py` (Green) and forbidden-phrase/leak `grep` per `quickstart.md`
- [X] T012 Commit and push changes to `origin/main` (keeping `v1.0.0` release tag unchanged)

## Dependencies
- **T001 → T002** (TDD Red) → **[T003–T010 parallel]** → **T011 → T012**
