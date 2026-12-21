# Feature Specification: GitHub 공식 가이드·Standard Readme 기반 `README.md` 개편 및 뱃지 추가

**Feature Branch**: `012-readme-modernization`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "깃헙 readme.md 작성 트랜드과 공식 레퍼런스, 공식 가이드에 맞춰서 뱃지 추가하고, readme.md의 구조 순서 내용을 다듬는 스펙 작성"

## Clarifications

### Session 2026-12-21

- Q: `test_release_docs.py`에 테스트를 추가하면 기존 `110 passed` 숫자가 즉시 바뀌는데, `README.md`의 테스트 뱃지를 어떻게 표기할까요? (`FR-001`, `FR-006`) → A: Option A — 숫자 대신 **`Tests | pytest (offline)`** 정적 뱃지를 사용해 낡음·유지보수 모순을 제거한다.
- Q: `보안 및 프라이버시 경계(Security)` 섹션을 설치·사용법 앞(배경 직후)으로 올릴까요? (`FR-003`, `SC-002`) → A: Option A — **배경·핵심 실측 결론 직후(설치 전)**에 간결한 보안 경계 섹션을 배치하고 상세는 `BOARD_AB_AND_PRIVACY_REALITY.md`로 연결한다.
- Q: 긴 디렉터리 트리를 `<details>` 접기 블록으로 감쌀까요? (`FR-005`) → A: Option A — 핵심 역할 분담은 항상 노출하고 상세 디렉터리 트리만 `<details>`로 접어 정보 손실 없이 가독성을 높인다.
- Q: CommonMark/GFM 한국어 `**` 강조 깨짐 자동 검사를 `README.md`와 `docs/` 전체 중 어디까지 적용할까요? (`FR-006`, `FR-007`) → A: Option A — **`README.md` + `docs/` 전체(7개 문서)**에 GFM 한국어 `**` flanking-delimiter 깨짐 검사 및 교정을 함께 적용한다.
- Q: 여백 규격(`MD022`/`MD031`/`MD032`/`MD058`) 교정과 자동 테스트 범위를 어디까지 적용할까요? (`FR-006`, `FR-008`) → A: Option A — **`README.md` + `docs/` 전체(7개 문서)**에 일괄 적용하고 `test_release_docs.py`에 회귀 검사를 추가한다.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 첫 화면 스캔 가능성 강화 및 정제된 뱃지 헤더 (Priority: P1)

처음 방문한 개발자·강사·훈련생이 저장소 첫 화면을 열자마자 **제목, 한 줄 설명, 4~5개 핵심 뱃지(클릭 이동 가능), AS IS/MIT 고지, 목차**를 통해 프로젝트의 성격·버전·테스트 상태·라이선스를 5초 이내에 파악할 수 있다.

**Why this priority**: 과도한 뱃지 나열(Badge Wall)이나 가짜 CI 뱃지는 신뢰도를 떨어뜨린다. GitHub 공식 문서 및 Standard Readme 규격에 맞는 절제된 헤더가 프로젝트의 첫인상과 신뢰성을 좌우한다.

**Independent Test**: `README.md` 상단을 열람해 (1) 뱃지가 5개 이하의 일관된 스타일(`flat`)로 배치되고, (2) 모든 뱃지가 클릭 가능한 링크로 감싸져 있으며, (3) 실제로 존재하지 않는 CI 워크플로우를 가리키는 가짜 뱃지가 없음을 확인한다.

**Acceptance Scenarios**:

1. **Given** 독자가 GitHub 저장소 첫 화면을 열 때, **When** 상단 헤더를 확인하면, **Then** 제목 → 한 줄 설명 → 5개 이하의 핵심 뱃지(Release `v1.0.0`, Python `3.12+`, Tests `pytest (offline)`, License `MIT`, Scope `AS IS · Educational`)가 일관된 스타일로 표시된다.
2. **Given** 독자가 각 뱃지를 클릭할 때, **When** 링크 대상을 확인하면, **Then** 실제 존재하는 대상(`LICENSE`, `pyproject.toml`, GitHub Release `v1.0.0`, 테스트·문서 섹션)으로 연결되며 깨진 링크나 미구현 CI 링크가 없다.
3. **Given** 저장소 `README.md` 길이가 150줄 내외일 때, **When** 헤더 직후를 확인하면, **Then** 주요 섹션으로 즉시 이동하는 목차(TOC)가 제공된다.

---

### User Story 2 - Standard Readme 기반 섹션 순서 재정렬 (Priority: P1)

방문자가 **가장 급한 정보(배경·핵심 실측 결론 → 설치 → 사용법 → 아키텍처/구조 → 벤치마크 → 보안·한계 → 상세 문서 → 라이선스)** 순서로 막힘 없이 따라 읽을 수 있다.

**Why this priority**: 현재 `README.md`는 역할 분담·디렉터리 구조가 설치/사용법보다 앞에 놓여 있어 첫 방문자가 빠르게 실행해 보기까지 스크롤이 길다.

**Independent Test**: `README.md`의 최상위 `##` 헤딩 순서가 “배경 및 핵심 결론 → 보안 및 프라이버시 경계 → 설치 → 사용법 → 구조/역할 → 벤치마크 → 상세 문서 → 라이선스”의 감소 긴급도 순서를 따름을 확인한다.

**Acceptance Scenarios**:

1. **Given** 처음 방문한 훈련생이 `README.md`를 위에서부터 읽을 때, **When** 목차 다음 섹션을 보면, **Then** 디렉터리 트리보다 먼저 **배경·3사례 실측 결론 요약**과 **설치(Install)·사용법(Usage)**이 나온다.
2. **Given** 독자가 보안·프라이버시 범위를 확인할 때, **When** 보안 섹션을 읽으면, **Then** `local`/`team_gpu`의 정확한 보장 범위(**워커 생성 트래픽 0바이트 — 프론티어·테스트·명세는 별도**)와 `BOARD_AB_AND_PRIVACY_REALITY.md` 링크가 명확히 제시된다.
3. **Given** 독자가 프로젝트의 전체 문서·픽스처·정본 JSON을 찾고자 할 때, **When** 상세 문서 섹션을 보면, **Then** `docs/` 7종, `benchmarks/case-08-rag-toolkit-ab/`, `specs/011-rag-toolkit-batch-ab/results_summary.json`, `.specify/memory/constitution.md`, `LICENSE`가 모두 유효한 상대 링크로 연결되어 있다.

---

### User Story 3 - 자동 검증 및 기존 테스트 계약 유지 (Priority: P2)

유지관리자가 개편된 `README.md`가 기존 문서 검증 테스트(`tests/unit/test_release_docs.py`) 및 공개 위생·링크 정합성 기준을 100% 통과함을 확인할 수 있다.

**Why this priority**: 섹션 재배치 과정에서 상대 링크가 깨지거나 필수 참조·보안 경계 문구가 누락되는 회귀를 막아야 한다.

**Independent Test**: `.venv/bin/pytest -q tests/unit/test_release_docs.py tests/unit/test_case08_fixture.py`가 모두 통과하고, 금지 과장 표현·개인 경로·키·내부 IP 검출이 0건이다.

**Acceptance Scenarios**:

1. **Given** `README.md`가 개편되었을 때, **When** 자동 문서 검증 테스트를 실행하면, **Then** 뱃지 수/형식(5개 이하, 클릭 링크), 목차 앵커, 필수 참조 토큰, 상대 링크 무결성, 금지 문구 0건이 모두 통과한다.
2. **Given** 모든 검증이 통과했을 때, **When** GitHub `main` 브랜치에 반영하면, **Then** 원격 저장소에서 뱃지·목차·구조가 정상 렌더링된다.

---

### Edge Cases

- **가짜/오래된 CI 뱃지 금지**: 저장소에 GitHub Actions 워크플로우(`.github/workflows/`)가 없으므로 `actions/workflows/ci.yml/badge.svg` 같은 가짜 뱃지나 금방 낡는 하드코딩 숫자 뱃지를 사용하지 않고, `Tests | pytest (offline)` 정적 뱃지를 사용한다.
- **뱃지 과밀(Badge Wall) 방지**: 상단 뱃지는 **최대 5개**, 동일 `style=flat`으로 통일해 모바일·데스크톱 모두 깔끔하게 표시한다.
- **기존 테스트·위생 계약 보존**: `010` `doc-hygiene-contract.md`의 금지 표현(`완전 사내`, `완전 로컬`, `zero-cloud-leakage` 등) 및 경로/키/IP 차단 규칙을 그대로 준수한다.
- **수치 정본 일치**: `case-06`(`-31.68%`), `case-07`(`+13.04% ~ +24.10%`), `case-08`(`-57.45% ~ -61.30%`, `164.00s`, `1,117줄`) 및 `110 passed` 수치가 기존 보고서와 100% 일치해야 한다.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `README.md` 상단 헤더는 제목 → 한 줄 설명 → **5개 이하의 일관된 `style=flat` 클릭 가능 뱃지**(Release `v1.0.0`, Python `3.12+`, Tests `pytest (offline)`, License `MIT`, Scope `Educational · AS IS`) → MIT/AS IS 안내 → 목차(TOC) 순서를 따라야 한다(MUST).
- **FR-002**: 저장소에 실제 CI 워크플로우가 없으므로 존재하지 않는 GitHub Actions 뱃지를 사용하지 않아야 하며, 모든 뱃지 링크는 유효한 실제 대상(파일/릴리스/섹션)을 가리켜야 한다(MUST).
- **FR-003**: `README.md`의 `##` 섹션 순서는 Standard Readme 및 GitHub 공식 가이드에 따라 **① 배경 및 핵심 실측 결론(추천 읽기 순서 포함) → ② 보안 및 프라이버시 경계(Security) → ③ 설치(Install) → ④ 사용법(Usage) → ⑤ 역할 분담 및 구조(Architecture & Layout) → ⑥ 모델 및 백엔드 벤치마크(Benchmarks) → ⑦ 상세 문서(Documentation) → ⑧ 라이선스(License)** 순서로 재배치해야 한다(MUST).
- **FR-004**: 목차(TOC)의 모든 `#앵커` 링크는 실제 본문 헤딩과 일치해 클릭 이동이 가능해야 한다(MUST).
- **FR-005**: 기존의 모든 필수 정보(역할 분담, 상세 디렉터리 트리는 `<details>` 접기 블록으로 보존, `init-project.sh`, `mcp_register`, `MCP` vs `Skill CLI` 및 `--tasks-file` 배열 `[...]` 안내, 3사례 실측 요약, 3종 백엔드·5개 모델 비교표, 보안 한계, 전체 문서 링크, `MIT`·AS IS 고지)는 누락 없이 유지되어야 한다(MUST).
- **FR-006**: `tests/unit/test_release_docs.py`를 확장(TDD Red → Green)해 뱃지 개수·클릭 링크·가짜 CI 부재·목차 존재·필수 섹션 순서를 자동 검증해야 한다(MUST).
- **FR-007**: `010` 공개 위생 계약(경로·키·IP·금지 보안 표현 0건) 및 상대 링크 무결성 검사를 통과한 뒤 `origin/main`에 발행해야 한다(MUST).
- **FR-008**: `README.md` 및 `docs/` 전체(7개 문서)는 CommonMark/GFM 한국어 `**` 강조 깨짐 패턴(닫는 `**` 직전 문장부호 `)`·`"`·`”`·`` ` `` + 직후 공백 없는 한글 조사, 예: `**...(별도)**를`)을 0건으로 유지해야 하며, `tests/unit/test_release_docs.py`에 해당 패턴 자동 회귀 검사를 추가해야 한다(MUST).
- **FR-009**: `README.md` 및 `docs/` 전체(7개 문서)는 가독성 여백 규격(`MD022` 헤딩 뒤 빈 줄, `MD031` 코드 펜스 앞뒤 빈 줄, `MD032` 목록/블록 구분, `MD058` 표 앞뒤 빈 줄)을 준수해야 하며, `tests/unit/test_release_docs.py`에 핵심 여백(`MD022`/`MD031`) 자동 회귀 검사를 추가해야 한다(MUST).

### Key Entities *(include if feature involves data)*

- **뱃지 항목 (`ReadmeBadge`)**: 라벨, `style=flat` 이미지 URL, 클릭 대상 URL, 실제 존재 검증 여부.
- **섹션 순서 (`ReadmeSectionOrder`)**: Standard Readme 기반 8개 주요 `##` 섹션 및 TOC 앵커 매핑.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `README.md` 상단 뱃지가 **5개 이하**, 모두 `style=flat` 및 클릭 가능 링크로 감싸져 있으며 깨지거나 가짜인 뱃지가 **0건**이다.
- **SC-002**: 최상위 `##` 섹션이 정의된 8단계 긴급도 순서(배경/결론 → 보안 → 설치 → 사용법 → 구조 → 벤치마크 → 상세 문서 → 라이선스)와 **100% 일치**한다.
- **SC-003**: 기존 필수 정보 및 문서 링크 손실 **0건**, 깨진 상대 링크 **0건**, 금지 과장 문구/민감 정보 노출 **0건**.
- **SC-004**: `tests/unit/test_release_docs.py` 및 `tests/unit/test_case08_fixture.py` **100% 통과**, `origin/main` 발행 완료.

## Assumptions

- 본 스펙은 `README.md`, `tests/unit/test_release_docs.py`, 그리고 GFM 한국어 `**` 깨짐이 검출된 `docs/` 라인만 수정하며, 런타임 코드(`src/`)는 건드리지 않는다.
- 기존 `v1.0.0` 릴리스 태그는 유지하고 `main` 브랜치 커밋·푸시로 발행한다.
- GitHub Actions CI 워크플로우 신설은 본 스펙 범위 밖이다(정직한 정적 `Tests: pytest (offline)` 뱃지 사용).
