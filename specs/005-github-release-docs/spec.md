# Feature Specification: GitHub 공개 저장소 패키징·문서화·릴리스 정비 (`005-github-release-docs`)

**Feature Branch**: `005-github-release-docs`
**Created**: 2026-12-18
**Status**: Draft
**Input**: User description: "깃헙 저장소에 프로젝트를 제대로 올리기 위한 스펙 작성: readme.md 작성, 라이센스 작성 - MIT 교육용 있는 그대로, 유지보수 제공안함, 파일 정리, 커밋 내역 정리, 프로젝트 설명 마크다운 문서 작성, 프로젝트 검토 검증 분석 문서 작성 등"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 공개 저장소 필수 진입 문서 (`README.md`, `LICENSE`) 구축 (Priority: P1)

외부 방문자와 학습자가 GitHub 저장소(`Ezenitac-AiService/agy-nim-worker`)에 들어왔을 때, `README.md`만 보고도 프로젝트 목적(프론티어 `agy` + 단독 NVIDIA NIM 원격 워커 분업), 설치·설정, MCP/Skill 사용법, `init-project.sh` 적용법, 보안 원칙, 모델 벤치마크 요약을 즉시 이해할 수 있다. 또한 `LICENSE`와 면책 고지를 통해 MIT 라이선스·교육용 "있는 그대로(AS IS)" 제공·유지보수 미제공 조건을 명확히 확인한다.

**Why this priority**: `README.md`와 `LICENSE`는 오픈소스 공개 저장소의 법적·기술적 기본 진입점이며, 현재 `pyproject.toml`이 참조하는 `README.md`가 누락되어 있다.

**Independent Test**: 루트에 `README.md` 및 `LICENSE`가 존재하고, `README.md` 내 모든 내부 상대 링크가 실제 파일로 해석되며, MIT 라이선스 전문 및 교육용/AS-IS/유지보수 미제공 고지가 포함되었는지 검증한다.

**Acceptance Scenarios**:

1. **Given** 공개 GitHub 저장소 루트일 때, **When** `README.md`를 열면, **Then** 프로젝트 개요, 아키텍처 다이어그램/구조, 설치 및 빠른 시작, MCP/Skill/초기화 스크립트 사용법, 모델 추천 요약, `docs/` 문서 링크, 라이선스 및 유지보수 미제공 안내가 누락 없이 표시된다.
2. **Given** 루트의 `LICENSE` 파일일 때, **When** 내용을 확인하면, **Then** 표준 MIT License 전문과 교육 목적·"있는 그대로(AS IS)"·유지보수 미제공 조건이 명확히 기재되어 있다.

---

### User Story 2 - 프로젝트 심층 설명 및 검토·검증·분석 문서 (`docs/`) 작성 (Priority: P1)

독자와 리뷰어는 `docs/` 하위 문서를 통해 ① 시스템 아키텍처·모듈 구조·보안 경계·Spec Kit 워크플로우 통합 방식(`docs/PROJECT_OVERVIEW.md`)과 ② `001`–`004` 전 과정의 4계층 테스트 피라미드(69개 오프라인 테스트), 실전 파일럿 감사(`AUD-001`–`AUD-004`), Stage 1/2 다중 모델 비교·추론/비추론·긴 코드·대용량 컨텍스트 검증 결과(`docs/VERIFICATION_AND_AUDIT.md`)를 한눈에 검토할 수 있다.

**Why this priority**: `specs/001`–`004`에 분산된 설계·검증·벤치마크 근거를 외부 독자용으로 정제·집약해야 프로젝트의 신뢰성과 재현성이 확보된다.

**Independent Test**: `docs/PROJECT_OVERVIEW.md`와 `docs/VERIFICATION_AND_AUDIT.md`가 실제 코드·테스트 수치(`69 passed`)·벤치마크 결과와 일치하고, 깨진 상대 링크나 개인 경로/시크릿 노출이 없음을 자동 검증한다.

**Acceptance Scenarios**:

1. **Given** `docs/PROJECT_OVERVIEW.md`와 `docs/VERIFICATION_AND_AUDIT.md`가 생성되었을 때, **When** 문서 내 경로·테스트 수·모델 벤치마크 수치를 실제 저장소와 대조하면, **Then** 모든 링크가 유효하고 시크릿이나 하드코딩된 개인 절대경로(`/Users/dev/...`)가 공개 문서에 노출되지 않는다.

---

### User Story 3 - 저장소 파일 정리, 시크릿 최종 점검 및 커밋 내역 정리 (Priority: P2)

유지보수자는 불필요한 잔여/임시 파일이 추적되지 않도록 저장소를 정리하고, 모든 공개 파일에 API 키나 민감 정보가 없음을 재확인한 뒤, 합의된 방식으로 커밋 내역을 정리해 `origin/main`에 안전하게 반영한다.

**Why this priority**: 공개 저장소에 임시 산출물이나 불필요한 파일이 남지 않고, 깔끔한 커밋 내역과 통과하는 테스트 상태로 릴리스 상태를 마감해야 한다.

**Independent Test**: `git status` clean, `pyproject.toml`의 `README.md` 참조 정상화, 전체 `.venv/bin/pytest -q` 통과, 시크릿 스캔 0건, 원격 `origin/main` 동기화 완료를 확인한다.

**Acceptance Scenarios**:

1. **Given** 모든 문서 작성과 파일 정리가 끝났을 때, **When** 최종 검증(링크 검사, 시크릿 스캔, `pytest`)을 실행하면, **Then** 모든 테스트가 100% 통과하고 시크릿 노출 0건 및 clean 워킹 트리 상태로 원격에 푸시된다.

---

### Edge Cases

- 공개 문서(`README.md`, `docs/*.md`)에 로컬 개발자 전용 절대경로(`/Users/dev/...`)나 실제 API 키, 계정 식별자(예: NVIDIA account ID)가 혼입되는 경우를 사전에 점검·제거해야 한다.
- `pyproject.toml`에 선언된 `readme = "README.md"`가 실제 파일과 일치해 editable 설치 및 빌드 시 경고가 없어야 한다.
- 이미 `origin/main`에 푸시된 공개 저장소에서 커밋 히스토리를 재작성(`rebase`/`squash --force`)할지, 비파괴 추가 커밋으로 정리할지 정책을 명확히 확정해야 한다.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 루트에 한국어(필요 시 핵심 영문 용어 병기) `README.md`를 작성하여 프로젝트 개요, 프론티어-워커 역할 분담, 디렉터리 구조, 설치 및 빠른 시작, MCP/Skill/`init-project.sh` 사용법, 보안 원칙, Top 5 모델 비교 요약, `docs/` 링크, MIT 라이선스 및 교육용/AS-IS/유지보수 미제공 고지를 포함해야 한다(MUST).
- **FR-002**: 루트에 `LICENSE` 파일을 작성하여 표준 MIT License 전문(2026, Ezenitac-AiService)과 교육/학습 목적·"있는 그대로(AS IS)" 제공·유지보수 및 지원 미제공 안내를 포함해야 한다(MUST).
- **FR-003**: `docs/PROJECT_OVERVIEW.md`에 아키텍처, `worker_core` 모듈별 책임, MCP/Skill 이중 인터페이스 계약, `scripts/init-project.sh` 무손실·멱등 초기화 구조, 보안 및 격리 경계(8대 헌법 원칙)를 정리해야 한다(MUST).
- **FR-004**: `docs/VERIFICATION_AND_AUDIT.md`에 오프라인 4계층 테스트 피라미드(Unit/Integration/Contract/E2E, `69 passed`), 실전 파일럿 감사(`AUD-001`–`AUD-004` 발견 및 조치), Stage 1(33종 스크리닝) 및 Stage 2(Top 5 긴 코드·대용량 컨텍스트·추론/비추론 비교) 결과, 한계점 및 개선 백로그를 정리해야 한다(MUST).
- **FR-005**: 저장소 전체 파일 정리(불필요 파일·캐시 추적 여부 점검, `pyproject.toml` `README.md` 정합성 확인) 및 공개 문서 내 상대 링크 유효성·시크릿/계정 ID 비노출 검증 테스트를 수행해야 한다(MUST).
- **FR-006**: 커밋 내역 정리 및 원격 반영은 이미 공개 푸시된 `origin/main`의 기존 4개 커밋 이력을 재작성(`--force`) 없이 보존하고, 문서·라이선스·저장소 정리 변경분을 깔끔한 추가 커밋 1–2개로 마감해 `origin/main`에 푸시해야 한다(MUST).

### Key Entities

- **ReleaseDocument**: 공개 저장소 문서(`README.md`, `LICENSE`, `docs/PROJECT_OVERVIEW.md`, `docs/VERIFICATION_AND_AUDIT.md`).
- **ReleaseAuditCheck**: 자동화된 공개 전 점검 결과(필수 파일 존재, 상대 링크 유효성, 시크릿/개인경로 0건, `pytest` 전체 통과).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `README.md`, `LICENSE`, `docs/PROJECT_OVERVIEW.md`, `docs/VERIFICATION_AND_AUDIT.md` 4개 핵심 공개 문서가 모두 생성되고 깨진 내부 링크가 0건이다.
- **SC-002**: 공개 문서 및 추적 파일 전체에서 API 키 문자열 노출 0건이 확인된다.
- **SC-003**: 문서 검증 테스트를 포함한 전체 `.venv/bin/pytest -q` 스위트가 100% 통과한다.
- **SC-004**: 정리된 커밋이 `origin/main`에 정상 반영되고 `git status`가 clean 상태다.

## Assumptions

- 저작권 표기는 조직명 `Ezenitac-AiService` 및 연도 `2026`을 사용한다.
- `specs/001`–`004`의 기존 Spec Kit 산출물은 개발 이력 및 근거 자료로 보존한다.
