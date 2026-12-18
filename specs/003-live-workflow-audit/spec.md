# Feature Specification: 실전 프로젝트 기반 MCP·Skill 및 Spec Kit 워크플로우 검증·한계 감사 (`003-live-workflow-audit`)

**Feature Branch**: `003-live-workflow-audit`
**Created**: 2026-12-18
**Status**: Draft
**Input**: User description: "완성된 mcp와 skill로 실제 프로젝트를 만들어가며, speckit 워크플로우에 워커가 제대로 동작하는지, 예외 상황은 뭐가 있는지, 문제점과 한계점은 뭐가 있는지 확인하는 작업의 스펙을 작성"

## Clarifications

### Session 2026-12-18

- Q: 파일럿 프로젝트를 어디에 생성해 검증하고, 감사 완료 후 파일럿 프로젝트 자체는 어떻게 처리할까요? (FR-001) → A: 형제 디렉터리(`/Users/dev/DEV/nim-pilot-app/`) 하위에 케이스별 폴더를 만들어 검증하고, 추후 재확인이 가능하도록 모두 보존
- Q: 3종 모델 비교 검증에서 주력 모델·제외 모델·대체 후보 탐색을 어떤 기준으로 판정할까요? (FR-004) → A: 통과율(<=3회) + 빈 응답/오류 없음 + 지연·토큰 효율로 판정, 3종 모두 미달 시 `/v1/models` 대체 후보 1~2종 추가 검증
- Q: 생성된 코드의 품질(Code Quality)을 어떤 판정자와 기준으로 평가할까요? (FR-004) → A: 정적 점검(AST/타입 힌트/docstring/잔존 텍스트 없음) + 프론티어(`agy`) `git diff` 리뷰 하이브리드

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 신규 프로젝트 초기화 및 Spec Kit + MCP/Skill 분업 실행 검증 (Priority: P1)

사용자는 `scripts/init-project.sh`로 새로운 독립 파일럿 프로젝트를 초기화한 뒤, Spec Kit 워크플로우(`constitution` → `specify` → `plan` → `tasks` → `[TEST]` Red → `[IMPL]` Green)를 따라 실제 기능을 구현하면서 프론티어(`agy`)와 원격 NIM 워커(MCP `nim_tdd_green` 및 Skill `scripts/nim_worker.py`)가 역할 분담대로 정상 동작하는지 확인한다.

**Why this priority**: 단위·모의 테스트를 통과한 워커가 실제 Spec Kit 프로젝트 수명주기 전체에서도 컨텍스트 절약과 TDD Green 루프를 유지하는지 확인하는 것이 핵심 목적이다.

**Independent Test**: 임시/파일럿 프로젝트 디렉터리에서 `init-project.sh` 실행 → 실패 테스트 작성(Red) → MCP `nim_tdd_green`으로 1개 모듈 구현(Green) → Skill `tdd-green` 및 `ask`로 다른 모듈 구현(Green) → `pre-commit` 커밋 통과까지 전 과정을 기록으로 검증한다.

**Acceptance Scenarios**:

1. **Given** `init-project.sh`로 초기화된 신규 파일럿 프로젝트와 실패하는 테스트(`[TEST]`)가 있을 때, **When** MCP `nim_tdd_green`을 호출하면, **Then** 프론티어 컨텍스트에 전체 코드를 싣지 않고 `target_file` 직접 저장, 테스트 통과, `diff_stat` 및 토큰/소요 시간 통계 반환이 정상 동작한다.
2. **Given** 동일 파일럿 프로젝트의 다른 태스크에서 MCP 대신 AGY Skill CLI(`scripts/nim_worker.py`)를 호출할 때, **When** `status`, `ask`, `tdd-green`을 실행하면, **Then** MCP 경로와 동일한 보안 차단·JSON 스키마·`usage.jsonl` 기록이 생성된다.

---

### User Story 2 - 실전 예외 상황·장애·경계 조건 스트레스 검증 (Priority: P1)

검증자는 실제 파일럿 프로젝트를 만드는 과정에서 발생할 수 있는 예외 상황(테스트 명령 화이트리스트 미포함, 다중 파일 의존성 변경, 모델이 테스트에 맞춰 잘못된 코드/코드펜스/누락 import를 생성하는 실패 루프, 429 레이트 리밋/타임아웃, 민감 파일·경로 탈출 시도, 동시 호출 쓰로틀)을 재현·관찰해 워커가 안전하게 실패/복구/차단하는지 확인한다.

**Why this priority**: 실제 개발 중에는 정상 경로보다 예외와 실패 복구(3회 재시도 한계, 429 백오프, 다중 파일 수정 불가 등)에서 워커의 실용성과 안전성이 드러난다.

**Independent Test**: 각 예외 시나리오(실패 후 2~3회차 자가 수정, 3회 초과 실패 요약 반환, 미허용 `test_command` 거부, `.env` 전송 차단, 동시 호출 `2.0초` 간격 유지)를 파일럿 프로젝트에서 실행하고 관찰 로그를 기록한다.

**Acceptance Scenarios**:

1. **Given** 1회차 생성 코드가 테스트를 통과하지 못하는 복합 요구사항 태스크가 주어졌을 때, **When** `nim_tdd_green`이 최대 3회 자율 수정을 수행하면, **Then** 에러 로그 끝부분 피드백만으로 통과하거나, 3회 초과 시 무한 루프 없이 `passed: false`와 `last_error_tail`을 반환한다.
2. **Given** `target_file` 단일 파일 범위를 넘어선 다중 파일 동시 수정이 필요한 태스크나 미지원 테스트 러너가 주어졌을 때, **When** 워커를 호출하면, **Then** 우회 실행 없이 명확한 오류/차단 사유를 반환한다.

---

### User Story 3 - 문제점·한계점 감사 리포트 및 개선 백로그 도출 (Priority: P2)

검증자는 파일럿 프로젝트 수행 중 관찰된 모든 동작 로그, `usage.jsonl` 통계, 실패 사례, 모델별 응답 품질·지연·토큰 효율, 그리고 Spec Kit 워크플로우와의 마찰 지점(예: 단일 `target_file` 제약, `context_files` 크기 한계, `test_command` 화이트리스트 제약, 추론 모델의 thinking 토큰/지연)을 체계적인 **실전 감사 리포트**와 **개선 백로그**로 정리한다.

**Why this priority**: 실전 검증의 최종 산출물은 "무엇이 잘 되고 무엇이 한계인지"에 대한 근거 기반 진단 리포트다.

**Independent Test**: 파일럿 실행 결과물과 `usage.jsonl` 통계를 바탕으로 재현 가능한 증거가 포함된 감사 리포트 문서가 작성되고, 모든 발견 항목에 심각도와 개선 방향이 기록되는지 확인한다.

**Acceptance Scenarios**:

1. **Given** 파일럿 프로젝트의 MCP/Skill 실행 및 예외 검증이 완료되었을 때, **When** 감사 리포트를 작성하면, **Then** 성공률, 모델별 지연/토큰 통계, 429 발생 여부, 발견된 문제점·한계점(심각도·재현 절차·권장 개선안 포함)이 누락 없이 정리된다.

---

### Edge Cases

- 파일럿 프로젝트가 단일 파일(`target_file`)이 아닌 여러 파일의 상호 의존 수정(예: `models.py` + `service.py` 동시 수정)을 요구할 때의 워커 한계.
- 추론(thinking) 기능이 활성화된 NIM 모델이 과도한 `reasoning_content`로 인해 응답 지연 또는 `max_tokens` 절단(`content` 빈 문자열/미완성 코드)을 일으키는 경우.
- `agy` 앱/IDE에서 MCP 서버 프로세스가 장시간 유휴 상태였다가 재호출되거나, `agy` CLI와 앱이 동시에 `2.0초` 쓰로틀 락에 경합하는 경우.
- 파일럿 프로젝트에 기존 테스트 프레임워크 외 도구(예: `uv run pytest`)를 사용할 때 `init-project.sh` 경고와 `nim_tdd_green` 거부 간의 워크플로우 마찰.
- 실환경 네트워크 단절 또는 NVIDIA NIM 429 연속 발생 시 프론티어 에이전트의 에스컬레이션 동작.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 검증 작업은 `agy-nim-worker` 본체 코드나 전역 `~/.gemini/config/mcp_config.json`을 훼손하지 않는 형제 디렉터리(`/Users/dev/DEV/nim-pilot-app/`) 하위의 케이스별 폴더에 `scripts/init-project.sh`로 초기화해 수행하고, 추후 재확인이 가능하도록 모든 케이스 산출물을 보존해야 한다(MUST).
- **FR-002**: 실제 외부 NVIDIA NIM API 호출은 사용자 승인 후에만 수행하며, 실행 전 전송 대상 파일 목록과 목적을 명시해야 한다(MUST).
- **FR-003**: 파일럿 프로젝트는 Spec Kit 기본 흐름(`constitution` → `specify` → `plan` → `tasks` → `[TEST]` → `[IMPL]`)을 최소 1회 이상 end-to-end로 수행하며, MCP(`nim_status`, `nim_ask`, `nim_tdd_green`)와 Skill CLI(`status`, `ask`, `tdd-green`) 양쪽 경로를 모두 실증해야 한다(MUST).
- **FR-004**: 검증 범위에는 등록된 3종 모델(`z-ai/glm-5.3-flash`, `nvidia/nemotron-3-ultra-550b-a55b`, `qwen/qwen4-35b-a3b`) 모두의 동일 TDD 태스크 세트(단순·중급 복합 로직 각 1개 이상) 비교 실측 결과(성공 여부, 반복 횟수, 지연 시간, 토큰 사용량, 빈 `content`/추론 파라미터 오류 여부, 429 발생 여부, 코드 품질 평가)가 포함되어야 하며, ① 3회 이내 통과율 ② 빈 응답/오류 없음 ③ 정적 점검(AST/타입 힌트/docstring/잔존 텍스트 없음) + 프론티어(`agy`) `git diff` 리뷰 기반 코드 품질 ④ 지연·토큰 효율을 기준으로 주력 모델·제외 모델을 판정하고 3종 모두 미달 시 `GET /v1/models`에서 대체 후보 1~2종을 추가 비교해야 한다(MUST).
- **FR-005**: 예외 상황 검증 시나리오(① 1회 실패 후 자가 수정 통과, ② 3회 초과 실패 종료, ③ 미지원 `test_command` 차단, ④ `.env*` 민감 파일 및 `repo_root` 탈출 차단, ⑤ 다중 파일 동시 수정 한계 확인, ⑥ `pre-commit` 훅 차단/통과)를 모두 실행하고 결과를 기록해야 한다(MUST).
- **FR-006**: 검증 완료 후 발견된 문제점, 한계점, 예외 처리 공백, Spec Kit 워크플로우 마찰 지점을 심각도(`CRITICAL`/`HIGH`/`MEDIUM`/`LOW`)와 재현 근거, 개선 제안과 함께 구조화된 감사 리포트로 산출해야 한다(MUST).
- **FR-007**: 모든 검증 과정 및 감사 리포트에서 실제 `NVIDIA_API_KEY` 및 `~/.config/nim-worker/api_key` 값은 절대 노출하지 않아야 한다(MUST).

### Key Entities

- **PilotProject**: `init-project.sh`로 생성된 격리 검증용 프로젝트(Spec Kit 아티팩트, `[TEST]` 파일, `target_file`, Git 훅 포함).
- **AuditFinding**: 검증 중 발견된 문제점/한계점(ID, 카테고리, 심각도, 재현 조건, 실제 동작, 기대 동작, 개선 제안).
- **ModelBenchmarkEntry**: 모델별 실측 기록(모델 ID, 인터페이스 `mcp|skill`, 작업 유형, `passed`, `iterations`, `duration_ms`, `prompt_tokens`, `completion_tokens`, `http_429_count`, `code_quality_score` [정적 점검 + 프론티어 `git diff` 리뷰]).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 격리된 파일럿 프로젝트에서 `init-project.sh` → Spec Kit → MCP 및 Skill 양 경로의 TDD Green 구현 → `pre-commit` 커밋까지 전 과정이 최소 1개 이상의 실제 기능으로 완주된다.
- **SC-002**: 정의된 6가지 예외/경계 시나리오(`FR-005`)가 100% 재현·관찰되고 실제 결과와 기대 결과의 일치/불일치가 기록된다.
- **SC-003**: 실측된 문제점·한계점 감사 리포트에 모델별 지연/토큰 통계(`usage.jsonl` 기반)와 심각도별 개선 백로그가 빠짐없이 포함된다.
- **SC-004**: 검증 산출물 및 로그 어디에서도 API 키 문자열이 0건 검출된다.

## Assumptions

- 전역 `~/.gemini/config/mcp_config.json`에 `nim-worker`가 등록되어 있고 `~/.config/nim-worker/api_key`(`0600`)가 유효하다.
- 실환경 NIM API 호출은 사용자 승인 후 최소한의 파일럿 태스크로만 수행해 크레딧과 40 RPM 한도를 절약한다.
