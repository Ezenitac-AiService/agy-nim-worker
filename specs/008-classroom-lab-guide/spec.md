# Feature Specification: 훈련생용 Spec Kit + 워커 실전 실습 안내서 (`008-classroom-lab-guide`)

**Feature Branch**: `008-classroom-lab-guide`

**Created**: 2026-12-18

**Status**: Draft

**Input**: User description: "실습 안내서가 너무 부실해. 환경 구성 - speckit 명령으로 스펙 작성 - 계획 작성 - 작업 작성 -> 워커를 어떻게 호출??? 이 부분이 훈련생들이 가장 궁금해할거란 말야, 이미 스크립트가 다 작성되어있으니 저 단계에서 speckit-implement를 호출하면 되는건지 퀵 스타트 문서는 그대로 놔두더라도, 실습 문서는 새로 작성해야 할거 같아"

## Clarifications

### Session 2026-12-18

- Q: 1부 관통 미니 프로젝트 실습에서 각 단계의 입력 예시를 어디까지 제공할까요? → A: Option A — 자연어 `/speckit-*` 프롬프트 예시 + 재현용 기대 `tasks.md` 및 수동 `tdd-batch` 샘플(`tasks.json` + 테스트 스니펫) 함께 수록
- Q: 다중 페르소나 심층 비판 분석 3건(`H1`, `H2`, `M1`)을 반영할까요? → A: 전부 수용 (`/speckit-implement` 위임 1줄 힌트 + 수동 `tdd-batch` 병기, 새 프로젝트 `pytest` 가상환경 준비 단계 추가, `GROQ_API_KEY` GUI MCP vs 터미널 Skill CLI 환경변수 전달 구분 안내)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 처음부터 끝까지 끊김 없는 Spec Kit + 워커 실습 여정 (Priority: P1)

훈련생(초심자 포함)은 기존 5분 치트시트(`docs/CLASSROOM_QUICKSTART.md`)를 보완하는 별도의 상세 실습 문서(`docs/CLASSROOM_LAB_GUIDE.md`)를 따라 하며, **① 사전 환경 구성 → ② 새 프로젝트 초기화 → ③ Spec Kit 단계별 실행(`/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks`) → ④ 구현 단계(`/speckit-implement`)에서 워커가 실제로 어떻게 호출·동작하는지**를 막힘 없이 완주한다.

**Why this priority**: 훈련생이 가장 혼란스러워하는 지점은 *"태스크까지 만들고 나서 워커를 사람이 직접 CLI로 호출해야 하는지, 아니면 `/speckit-implement`만 치면 에이전트가 알아서 워커를 부르는지"* 이다. 이 흐름과 내부 동작 원리를 명확히 풀어야 실제 수업 실습이 가능해진다.

**Independent Test**: 훈련생이 `docs/CLASSROOM_LAB_GUIDE.md`의 순서만 보고 새 프로젝트를 초기화한 뒤, Spec Kit 명령을 차례로 실행하고 `/speckit-implement`를 통해 워커 위임 구현 및 테스트 통과까지 완료할 수 있는지 점검한다.

**Acceptance Scenarios**:

1. **Given** 환경 구성과 프로젝트 초기화를 마친 훈련생이 `/speckit-tasks`까지 완료했을 때, **When** 안내서의 구현 단계 설명을 읽으면, **Then** 사람이 수동으로 워커를 호출하지 않고 `/speckit-implement`를 실행하면 프론티어 에이전트가 프로젝트 규칙에 따라 `[TEST]`(Red)를 직접 작성한 뒤 `[IMPL]`(Green) 단계에서 자동으로 워커를 호출한다는 사실과 조건(150줄+ / 배치 / 대용량 컨텍스트)을 명확히 이해한다.
2. **Given** MCP 연결이 안 되었거나 특정 프로필(`nim` / `groq` / `team_gpu`)을 수동으로 시험하고 싶은 훈련생이 있을 때, **When** 안내서의 수동/폴백 호출 절차를 따르면, **Then** CLI 폴백 및 프로필 지정 방법을 그대로 따라 실행해 동일한 결과를 확인할 수 있다.

---

### User Story 2 - 단계별 입력 예시, 기대 출력 및 워커 동작 확인법 (Priority: P1)

훈련생은 각 단계(`/speckit-specify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-implement`, `/speckit-converge`)마다 **실제 복붙 가능한 입력 프롬프트 예시**, **생성되는 파일 위치**, **워커가 실제로 호출되었는지 확인하는 방법(로그/요약/체크포인트)** 을 한눈에 확인한다.

**Why this priority**: 추상적인 명령어 나열만으로는 훈련생이 자기 화면에서 지금 정상 진행 중인지, 프론티어가 혼자 다 짜버린 것인지, 워커가 일을 한 것인지 구분할 수 없다.

**Independent Test**: 안내서에 각 Spec Kit 단계별 구체적 입력 예시와 예상 결과물, 그리고 워커 호출 여부·토큰/시간 확인 방법이 빠짐없이 수록되어 있는지 검증한다.

**Acceptance Scenarios**:

1. **Given** 훈련생이 **1부: 단일 관통 미니 프로젝트 예제**(2–3개 모듈 — 예: 150줄+ 배치 위임 대상과 50줄 미만 프론티어 단독 대상 혼합)를 따라 한 뒤 **2부: 내 프로젝트 적용용 범용 프롬프트 템플릿**으로 실습을 이어갈 때, **When** `/speckit-implement`를 실행하면, **Then** 어떤 태스크는 프론티어가 직접 처리하고 어떤 태스크는 워커가 처리하는지 화면 출력과 상태 로그를 통해 직접 판별할 수 있고, 이후 자신만의 프로젝트에도 즉시 응용할 수 있다.

---

### User Story 3 - 실습 중 흔한 오류 해결(Troubleshooting) 및 프로필 전환 실습 (Priority: P2)

훈련생은 실습 도중 마주치는 대표 문제(테스트 미통과/스킵 차단, 8,000 TPM 초과, 5분 캐시 TTL 주의, `team_gpu` LAN 연결 전환, `init-project.sh` 기존 파일 충돌 병합)를 안내서의 체크리스트로 스스로 해결하고, 클라우드 실습(`nim` / `groq`)에서 사내 LAN(`team_gpu`)으로 안전하게 전환하는 실습까지 마친다.

**Why this priority**: 20명이 동시에 실습하는 현장에서는 동일한 환경·한도·네트워크 이슈가 반복되므로 자가 진단 가이드가 없으면 강사에게 질문이 집중된다.

**Independent Test**: 대표 오류 시나리오 5종 이상에 대해 원인·확인 방법·해결 명령이 문서에 정리되어 있고, 기존 `docs/CLASSROOM_QUICKSTART.md` 파일은 원본 그대로 보존되는지 확인한다.

**Acceptance Scenarios**:

1. **Given** 기존 `docs/CLASSROOM_QUICKSTART.md`가 저장소에 존재할 때, **When** 새 실습 안내서(`docs/CLASSROOM_LAB_GUIDE.md`)가 작성·연결되면, **Then** `docs/CLASSROOM_QUICKSTART.md`는 변경 없이 유지되고, `README.md` 등에서 새 상세 실습 안내서로 자연스럽게 연결된다.

---

### Edge Cases

- **프론티어가 워커를 안 부르고 직접 구현하는 경우**: 150줄 미만 소형 태스크에서는 규칙상 프론티어가 직접 처리하는 것이 정상임을 설명해 훈련생의 혼동을 방지한다.
- **MCP 미등록 / 오프라인 상태**: MCP 도구가 보이지 않을 때 스킬 CLI 폴백으로 전환하거나 등록 상태를 점검하는 절차를 제공한다.
- **시크릿 안전 원칙 준수**: 실습 안내서 내 모든 예시는 실제 키·로컬 사용자 절대 경로·내부 사설 IP를 노출하지 않는 안전한 플레이스홀더를 사용한다.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 기존 `docs/CLASSROOM_QUICKSTART.md`는 수정하지 않고 그대로 보존한 채, 새로운 상세 실습 안내서 `docs/CLASSROOM_LAB_GUIDE.md`를 작성해야 한다(MUST).
- **FR-002**: 새 실습 안내서는 ① 사전 환경 구성(가상환경·키 `0600` 저장·프로필 설정·MCP 등록), ② 새 프로젝트 초기화(`init-project.sh`) 및 **새 프로젝트 전용 `pytest` 환경 준비**(`uv venv .venv && uv pip install pytest`), ③ **1부: 단일 관통 미니 프로젝트 실습**(프론티어 단독 소규모 태스크 + `nim_tdd_batch` 150줄+/배치 태스크 혼합 예제로 `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement` → `/speckit-converge` 완주, 자연어 프롬프트 예시와 함께 재현용 기대 `tasks.md` 및 수동 `tdd-batch` 샘플 `tasks.json`·테스트 스니펫 수록), ④ **2부: 내 프로젝트 적용용 범용 프롬프트 템플릿**을 순서대로 제공해야 한다(MUST).
- **FR-003**: 안내서는 **`/speckit-implement` 실행 시 프론티어(`agy`)와 워커 간의 실제 호출 메커니즘**(프로젝트 지침·스킬에 의한 자동 라우팅, **워커 위임을 확실히 유도하는 1줄 프롬프트 힌트**, 수동 CLI 호출 방법, `[TEST]` Red 프론티어 담당 vs `[IMPL]` Green 워커 위임, 150줄+/배치 위임 조건, 무재읽기 `quality_gate` 요약 확인)을 다이어그램과 단계별 설명으로 명확히 풀어야 한다(MUST).
- **FR-004**: 안내서는 워커 호출 여부를 훈련생이 직접 검증하는 방법(응답 요약 내 `quality_gate`·워커 토큰 보고 확인, 사용량 로그 타임스탬프/모델 확인)을 포함해야 한다(MUST).
- **FR-005**: 안내서는 `nim` / `groq`(GUI MCP 환경변수 반영 vs 터미널 Skill CLI `GROQ_API_KEY` 주입 구분 포함) 클라우드 실습에서 `team_gpu`(사내 LAN GPU 서버, 외부 전송 0바이트)로 전환하는 실습 절차와 현장 트러블슈팅(5종 이상)을 포함해야 한다(MUST).
- **FR-006**: `README.md`의 문서 목록에서 `docs/CLASSROOM_LAB_GUIDE.md`를 연결하고, 문서 검증 테스트(`tests/unit/test_release_docs.py` 등)를 통과하며 시크릿·로컬 경로 노출이 0건이어야 한다(MUST).

### Key Entities

- **LabStage**: 실습 단계 단위(단계 번호, 목표, 실행 명령/프롬프트 예시, 생성 산출물, 확인 체크포인트).
- **WorkerInvocationPath**: 구현 단계에서 워커가 호출되는 경로(자동 MCP 위임 경로 vs 수동 CLI 폴백 경로, 트리거 조건 및 검증 신호).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 훈련생이 별도 구두 설명 없이도 환경 구성부터 `/speckit-implement` 워커 위임 구현·테스트 검증·`/speckit-converge`까지 전 과정을 따라 할 수 있도록 모든 단계의 입력 예시와 확인 기준이 누락 없이 제공된다.
- **SC-002**: "태스크 작성 후 워커를 어떻게 호출하는가"에 대한 자동 호출(`/speckit-implement`) 원리와 수동 폴백 방법이 명시적으로 구분·설명된다.
- **SC-003**: `docs/CLASSROOM_QUICKSTART.md`가 원본 그대로 보존되고, `docs/CLASSROOM_LAB_GUIDE.md`와 `README.md` 링크가 전체 오프라인 테스트 스위트에서 100% 통과한다.
- **SC-004**: 새 실습 안내서에 실제 API 키 패턴이나 개인 로컬 절대 경로가 0건 포함된다.

## Assumptions

- 실습 대상 프로젝트는 Python(`pytest`) 기반의 `init-project.sh` 초기화 환경을 기본으로 안내한다.
- 훈련생의 로컬 환경에는 `uv`, Python 3.12, `agy`, `specify` CLI가 설치되어 있거나 사전 안내에 따라 설치할 수 있다.
