# Feature Specification: 단독 NVIDIA NIM 원격 워커 (agy-nim-worker)

**Feature Branch**: `001-nvidia-nim-worker`
**Created**: 2026-12-18
**Status**: Draft
**Input**: User description: "Antigravity(agy CLI + 앱/IDE) + GitHub Spec Kit TDD 환경에서, 기존 로컬 LLM 워커와 완전히 분리된 단독 NVIDIA NIM 워커(nim-worker) 구축 사양(spec.md)을 작성해 줘."

## Clarifications

### Session 2026-12-18

- Q: MCP 서버(`nim-worker`)와 AGY Skill(`.agents/skills/nim-worker/`) 두 인터페이스를 모두 구축할까요, 아니면 하나만 구축할까요? → A: MCP 서버와 AGY Skill 둘 다 구축 (동일 `worker_core` 공유)
- Q: `agy` 앱과 CLI에서 동시 호출 시 적용할 기본 최소 호출 간격(쓰로틀)을 몇 초로 설정할까요? (FR-007) → A: 기본 최소 호출 간격 2.0초 (40 RPM 한도 대비 여유 확보, 설정으로 재정의 가능)
- Q: `~/.gemini/config/mcp_config.json` 파일이 존재하지만 비어 있는(0바이트 또는 공백) 상태일 때 병합 등록 도구는 어떻게 동작해야 할까요? (FR-014) → A: 빈 파일은 백업 후 초기화, 비어 있지 않은 파손 JSON만 안전 중단
- Q: `NIM_MODEL` 환경 변수와 `~/.config/nim-worker/config.json` 모두에 모델 ID가 지정되지 않은 상태에서 `ask` 또는 `tdd-green`을 호출하면 어떻게 동작해야 할까요? (FR-004) → A: `status`에서는 조회 가능 모델 안내, `ask`/`tdd-green`은 모델 미지정 시 즉시 거부
- Q: `tdd-green`의 `test_command` 검증에서 허용된 테스트 러너(`pytest`, `npm test`, `cargo test`, `go test`)에 어떤 인자 수준까지 허용할까요? (FR-011) → A: 안전 플래그 + `repo_root` 내 경로만 허용, 설정/코드실행 플래그 거부
- Q: `tdd-green`이 신규 파일(untracked)을 생성하거나 기존 변경사항이 있는 저장소에서 실행될 때, 반환하는 `git diff --stat` 범위를 어떻게 처리할까요? (User Story 3) → A: `target_file` 한정 `git diff --stat` + untracked 신규 파일 시 줄 수 요약 반환
- Q: `agy` 앱과 CLI가 동시에 워커를 호출할 때 파일 락(`fcntl.flock`)을 HTTP 요청·`Retry-After` 대기 전체 구간 동안 유지할까요, 아니면 다음 호출 허용 시각(슬롯) 예약 동안만 짧게 점유할까요? (FR-007, FR-008) → A: 슬롯 예약 시에만 락 점유 후 즉시 해제, 대기·HTTP I/O·백오프는 락 밖에서 수행

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 독립 코어 및 상태 점검 (`status`) (Priority: P1)

사용자와 Antigravity(`agy`) 에이전트는 작업 시작 전 NVIDIA NIM 워커가 기존 로컬 추론 엔진과 무관하게 독립 동작하는지, 인증 키·키 파일 권한·엔드포인트 도달 여부·설정된 모델 ID 및 조회 가능 모델 수를 즉시 확인한다.

**Why this priority**: 워커의 독립성, 자격 증명 안전성, 엔드포인트 연결 상태를 가장 먼저 검증해야 이후 모든 코드 생성 및 TDD 루프가 안전하게 동작한다.

**Independent Test**: 모의 HTTP/HTTPS 서버와 임시 설정/시크릿 파일만으로 `status`를 호출해 키 없음, 정상, 키 파일 권한 불량(예: `0644`), 엔드포인트 장애 상태를 검증하고 출력 어디에도 키 값이 노출되지 않음을 확인한다.

**Acceptance Scenarios**:

1. **Given** 유효한 API 키(환경 변수 또는 권한 `0600` 시크릿 파일)와 도달 가능한 엔드포인트가 구성되어 있을 때, **When** `status`를 호출하면, **Then** 엔드포인트 도달 여부(`true`), 인증 키 설정 여부(`true`, 키 값 미노출), 키 파일 권한 점검 결과, 조회 가능한 모델 수 및 현재 설정 모델 ID를 JSON으로 반환한다.
2. **Given** API 키가 없거나 엔드포인트에 도달할 수 없을 때, **When** `status`를 호출하면, **Then** 실패 원인을 명확한 요약으로 반환하며 민감 정보나 키 문자열을 출력하지 않는다.

---

### User Story 2 - 파일 기반 직접 입출력 코드 생성 및 질의 (`ask`) (Priority: P1)

에이전트는 프론티어 컨텍스트를 소모하지 않고 대용량 컨텍스트 파일들을 원격 NIM에 전달해 결과를 지정된 대상 파일에 직접 저장한다. 워커는 요청 전 민감 파일과 작업 루트(`repo_root`) 외부 경로를 차단하고, 응답의 단일 마크다운 코드 펜스를 제거해 저장한 뒤 짧은 요약·토큰 통계·소요 시간만 반환한다.

**Why this priority**: 프론티어 컨텍스트 절약과 보안(민감 파일 차단·경로 탈출 방지)이 이 워커의 핵심 존재 이유다.

**Independent Test**: 모의 `/v1/chat/completions` 서버와 임시 `repo_root`를 구성해 `output_path` 지정 시 파일 직접 저장 및 본문 미반환, 미지정 시 본문 반환, 단일 코드 펜스 제거, 민감 파일 및 `repo_root` 외부 경로(`..`, 절대경로, 심볼릭 링크 탈출) 거부를 검증한다.

**Acceptance Scenarios**:

1. **Given** `repo_root` 내부의 정상 `context_files`와 `output_path`가 주어졌을 때, **When** `ask`를 호출하면, **Then** 원격 응답을 단일 코드 펜스 제거 후 `output_path`에 저장하고 응답 본문 대신 저장 경로·요약·토큰 통계·소요 시간만 반환한다.
2. **Given** `context_files`에 `.env*`, `*.pem`, `*.key`, `*secret*`, `*credential*`, `id_rsa*` 또는 민감 파일로 향하는 심볼릭 링크가 포함되었거나 `repo_root` 외부 경로가 지정되었을 때, **When** `ask`를 호출하면, **Then** 원격 API를 호출하지 않고 즉시 거부 오류를 반환한다.

---

### User Story 3 - 자율 TDD Green 루프 실행 (`tdd-green`) (Priority: P1)

프론티어 에이전트가 실패하는 테스트(`[TEST]`, Red)를 작성한 뒤, 워커는 `task_spec`, `test_files`, `target_file`, `test_command`, `repo_root`를 입력받아 구현 생성·저장 -> 허용된 테스트 실행 -> 실패 시 출력 끝부분만 재주입해 최대 3회 자율 수정(TDD Green)을 수행하고, 최종 통과 여부·`target_file` 범위의 변경 요약(`git diff --stat -- <target_file>` 또는 신규 파일 시 `new file: <target_file> (N lines)`)·재시도 횟수·소요 시간·누적 토큰 수(실패 시에만 마지막 에러 로그 요약)를 반환한다.

**Why this priority**: 프론티어(설계/테스트)와 NIM 워커(TDD Green 구현 루프)의 역할 분담을 실현하는 핵심 워크플로우다.

**Independent Test**: 모의 서버가 1회차에 실패하는 코드를, 2회차에 통과하는 코드를 반환하도록 구성해 1회 통과, 2회차 통과, 3회 초과 실패 요약 반환, 명령 화이트리스트 및 셸 주입 차단·타임아웃을 검증한다.

**Acceptance Scenarios**:

1. **Given** 실패하는 테스트 파일과 허용된 `test_command`가 주어졌을 때, **When** `tdd-green`을 호출하면, **Then** 구현을 생성·저장하고 테스트를 실행해 통과할 때까지 최대 3회 수정하며 최종 통과 여부, `git diff --stat`, 재시도 횟수, 소요 시간, 누적 토큰 수를 반환한다.
2. **Given** 3회 재시도 후에도 테스트가 실패할 때, **When** 루프가 종료되면, **Then** `passed: false`, 재시도 횟수, 마지막 에러 출력 끝부분 요약만 반환하고 무한 재시도를 수행하지 않는다.
3. **Given** 허용 목록에 없는 테스트 명령이나 셸 체이닝(`;`, `&&`, `|` 등)이 포함된 명령이 전달될 때, **When** `tdd-green`을 호출하면, **Then** 실행을 즉시 거부한다.

---

### User Story 4 - 단독 stdio MCP 서버 및 AGY Skill 이중 인터페이스 (Priority: P2)

사용자는 Antigravity(`agy` 앱/IDE 및 CLI)에서 stdio MCP 서버(`nim-worker`) 또는 AGY Skill(`.agents/skills/nim-worker/`) 중 어느 경로로 호출하더라도 동일한 입력 검증, 민감 파일 차단, JSON 출력 계약, JSONL 사용량 로그 형식을 경험한다. 또한 전역 `~/.gemini/config/mcp_config.json` 등록 시 기존 MCP 서버 항목을 보존하고 백업을 생성한다.

**Why this priority**: `agy` 앱/IDE와 CLI 환경 모두에서 동일한 보안·계약으로 워커를 사용할 수 있어야 일관된 개발 워크플로우가 성립한다.

**Independent Test**: 동일 입력에 대해 MCP 도구(`nim_status`, `nim_ask`, `nim_tdd_green`)와 Skill CLI(`status`, `ask`, `tdd-green`)가 동일한 보안 차단, JSON 스키마, `usage.jsonl` 레코드를 생성하는지 검증하고, 임시 `mcp_config.json` 병합 시 백업 및 기존 항목 보존을 확인한다.

**Acceptance Scenarios**:

1. **Given** 기존 다른 MCP 서버 항목이 들어 있는 `mcp_config.json`이 있을 때, **When** `nim-worker` 병합 등록을 수행하면, **Then** 기존 파일 백업을 생성하고 다른 서버 항목을 손실 없이 보존한 채 `nim-worker` 항목만 추가하며 API 키 평문은 기재하지 않는다.
2. **Given** 동일한 정상/차단 입력이 주어졌을 때, **When** MCP 도구와 Skill CLI를 각각 호출하면, **Then** 두 인터페이스 모두 동일한 JSON 응답 스키마와 동일한 `usage.jsonl` 로그 형식을 출력한다.

---

### User Story 5 - 타 프로젝트 재사용 템플릿 세트 및 실환경 스모크 검증 (Priority: P3)

사용자는 다른 Spec Kit 프로젝트에도 동일한 프론티어-워커 분업 체계를 바로 이식할 수 있도록 `GEMINI.md` 템플릿, `constitution.md` TDD 조항 템플릿, Git `pre-commit` 훅 템플릿을 제공받는다. 또한 사용자 승인 후 실환경 NVIDIA NIM API를 대상으로 스모크 검증을 수행할 수 있다.

**Why this priority**: 구축한 워커를 다른 저장소로 재사용하고, 실제 NIM 엔드포인트와 모델 동작을 최종 확인해 실전 투입 가능성을 보장한다.

**Independent Test**: 템플릿 파일 존재 및 필수 규칙 포함 여부 확인, 실패 테스트 상태에서 `pre-commit` 훅 커밋 차단 검증, 사용자 승인 후 실환경 `/v1/models` 조회 및 더미 TDD 태스크 실행을 수행한다.

**Acceptance Scenarios**:

1. **Given** 실패하는 테스트가 존재하는 Git 저장소에 `pre-commit` 훅 템플릿을 적용했을 때, **When** 커밋을 시도하면, **Then** 훅이 커밋을 차단한다.
2. **Given** 사용자 승인과 유효한 `NVIDIA_API_KEY`가 주어졌을 때, **When** 실환경 스모크 검증을 실행하면, **Then** `GET /v1/models` 응답, 소규모 더미 TDD 태스크의 MCP/Skill 양 경로 통과 여부, 민감 더미 파일(`.env.test`) 전송 거부가 확인된다.

---

### Edge Cases

- API 키가 빈 문자열이거나 공백만 포함된 경우, 또는 잘못된 형식인 경우 인증 실패로 즉시 처리하고 마스킹한다.
- SSL 인증서 오류, DNS 실패, 연결 타임아웃 등 네트워크 단절 시 무한 대기하지 않고 타임아웃 후 명확한 오류 요약을 반환한다.
- 원격 서버가 비정상 JSON, 빈 응답 본문, 또는 `usage` 필드가 누락된 응답을 반환할 때 크래시 없이 안전하게 처리(토큰 필드는 null 또는 0으로 안전 기록)한다.
- 입력 파일 또는 테스트 출력에 UTF-8이 아닌 인코딩 오류가 포함될 때 대체 문자로 안전 디코딩하거나 명확한 파일 오류를 반환한다.
- 전역 `~/.gemini/config/mcp_config.json`이 존재하지 않으면 새로 생성하고, 빈 파일(0바이트/공백)이면 백업 후 안전 초기화하며, 비어 있지 않은 손상된 JSON이면 수정하지 않고 안전 중단한다.
- 대상 NIM 모델이 확장 추론 파라미터(예: `chat_template_kwargs.reasoning_effort`)를 HTTP 400으로 거부할 때 해당 확장 필드를 제거한 일반 본문으로 1회 자동 폴백한다.
- `agy` 앱과 CLI에서 다중 프로세스가 동시에 워커를 호출할 때 파일 락 기반 직렬화/최소 호출 간격 제한으로 RPM 한도 초과를 완화한다.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 시스템은 기존 로컬 추론 워커(Strata, llama.cpp, Ollama, LM Studio, `127.0.0.1:8080` 등)와 어떠한 설정·코드·런타임 의존성도 공유하지 않는 완전 독립 구조로 동작해야 한다(MUST).
- **FR-002**: 공통 코어(`worker_core`)는 OpenAI 호환 API(`/v1/models`, `/v1/chat/completions`)를 대상으로 동작하며, 기본 엔드포인트는 `https://integrate.api.nvidia.com/v1`로 두되 `NIM_BASE_URL` 환경 변수 또는 `~/.config/nim-worker/config.json`으로 재정의 가능해야 한다(MUST).
- **FR-003**: 인증 키는 `NVIDIA_API_KEY` 환경 변수 -> `~/.config/nim-worker/api_key` 파일 순서로 로드하며, 시크릿 파일 권한이 `0600`보다 넓으면(예: `0644`, 그룹/타인 읽기 가능) 보안을 위해 키 로드를 즉시 거부하고 `chmod 600` 안내 오류를 반환해야 한다(MUST).
- **FR-004**: 모델 ID는 코드에 하드코딩하지 않고 `~/.config/nim-worker/config.json` 또는 `NIM_MODEL` 환경 변수로 지정한다(MUST). `status` 호출 시에는 미지정 상태에서도 `/v1/models` 조회 가능 모델 목록 요약을 안내해야 하며, `ask` 및 `tdd-green` 호출 시 모델 ID가 지정되지 않았으면(호출 인자·환경 변수·설정 모두 부재) 원격 추론을 시도하지 않고 명확한 설정 안내 오류로 즉시 거부해야 한다(MUST).
- **FR-005**: 시스템은 원격 전송 전 `context_files`와 `test_files`에 민감 파일 패턴(`.env*`, `*.pem`, `*.key`, `*secret*`, `*credential*`, `id_rsa*` 등)이 포함되었는지 심볼릭 링크의 실제 대상 경로까지 해석해 검사하고, 일치 시 즉시 거부해야 한다(MUST).
- **FR-006**: 시스템은 모든 파일 읽기/쓰기 경로가 `repo_root` 내부인지 검증하여 `..`, 외부 절대경로, 심볼릭 링크를 통한 `repo_root` 외부 탈출을 차단해야 한다(MUST).
- **FR-007**: 시스템은 `agy` 앱과 CLI에서의 동시 호출 시 RPM 한도를 보호하기 위해 파일 락(`fcntl.flock` 등)으로 다음 호출 슬롯(기본 최소 간격 `2.0초`, 40 RPM 한도 대비 여유, 설정·환경 변수로 변경 가능)을 예약하는 동안만 짧게 락을 점유하고 즉시 해제한 뒤, 실제 쓰로틀 대기·HTTP I/O·`Retry-After` 백오프는 락 밖에서 수행해야 한다(MUST).
- **FR-008**: 시스템은 HTTP 429 및 일시적 5xx 오류 발생 시 `Retry-After` 헤더(존재 시)를 우선 존중하는 지수 백오프 + 지터로 최대 3회까지 재시도하고, 한도 초과 시 재시도 횟수·HTTP 상태·권장 대기 정보만 담아 실패 종료해야 한다(MUST). 모든 원격 요청에는 타임아웃을 강제해야 한다(MUST).
- **FR-009**: 시스템은 선택적 추론 확장 파라미터(예: `chat_template_kwargs.reasoning_effort`)를 지원하되, 대상 모델이 HTTP 400으로 거부하면 해당 확장 필드를 제거한 일반 요청 본문으로 1회 자동 폴백해야 한다(MUST).
- **FR-010**: 시스템은 모델 응답이 단일 마크다운 코드 펜스로 감싸여 반환되면 이를 제거해 `output_path` 또는 `target_file`에 저장해야 한다(MUST).
- **FR-011**: `tdd-green` 테스트 실행은 허용된 테스트 러너 화이트리스트(`pytest`, `npm test`, `cargo test`, `go test` 등)만 허용하고 `shell=False`로 실행하며 기본 120초 타임아웃을 강제해야 한다(MUST). 인자는 `repo_root` 내부 테스트 경로와 안전한 출력 제어 플래그(예: `-q`, `-v`, `--tb=short`)만 허용하고, 셸 체이닝·경로 탈출(`..`, 외부 절대경로)·설정 오버라이드/임의 코드 실행 플래그(`-c`, `-e`, `-o`, `--eval` 등)는 즉시 거부해야 한다(MUST).
- **FR-012**: 시스템은 `~/.local/state/nim-worker/usage.jsonl`에 시각, 인터페이스(`mcp`|`skill`), 모델 ID, 성공 여부, 재시도 횟수, HTTP 상태, 소요 시간, 프롬프트/생성 토큰 수를 누적 기록하되, API 키·프롬프트 원문·소스 코드는 절대 기록하지 않아야 한다(MUST).
- **FR-013**: 단독 stdio MCP 서버(`nim-worker`)는 `nim_status`, `nim_ask`, `nim_tdd_green` 3종 도구를 제공해야 하며, 외부 네트워크 리스닝 서버를 열지 않고 stdio로만 통신해야 한다(MUST).
- **FR-014**: `~/.gemini/config/mcp_config.json` 병합 등록 시 기존 파일 백업을 선행하고, 다른 MCP 서버 항목을 수정·삭제하지 않으며, API 키 평문을 설정 파일에 기재하지 않아야 한다(MUST). 기존 파일이 빈 파일(0바이트 또는 공백)이면 백업 후 `{"mcpServers": ...}` 구조로 안전하게 초기화하며, 비어 있지 않은 파손된 JSON 파일 발견 시 수정 없이 안전 중단해야 한다(MUST).
- **FR-015**: 단독 AGY Skill(`.agents/skills/nim-worker/`)은 `SKILL.md`와 `scripts/nim_worker.py`로 구성되며, `status`, `ask`, `tdd-green` 서브커맨드가 MCP 도구와 동일한 입력 검증·민감 파일 차단·JSON 출력 계약·JSONL 로그 형식을 제공해야 한다(MUST).
- **FR-016**: `SKILL.md`는 에이전트가 API 키를 직접 읽거나 출력·전송하지 않고 반드시 `scripts/nim_worker.py`를 호출해 JSON 요약과 `git diff`만 읽으며, 민감 파일 차단 또는 429·네트워크 실패 시 우회 없이 사용자에게 보고하도록 명시해야 한다(MUST).
- **FR-017**: 프로젝트 재사용용 템플릿 세트(`GEMINI.md` 템플릿, `constitution.md` TDD 조항 템플릿, Git `pre-commit` 훅 템플릿)를 제공해야 한다(MUST).
- **FR-018**: 모든 API 키 및 인증 토큰은 표준출력, 표준에러, JSONL 로그, 예외 메시지, 에이전트 반환 JSON 어디에도 노출되지 않고 마스킹되어야 한다(MUST).

### Key Entities

- **WorkerConfig**: 엔드포인트 URL, 기본 모델 ID, 타임아웃, 쓰로틀 간격, 재시도 상한 등 워커 동작 설정.
- **CredentialSource**: API 키 출처(`env` 또는 `file`), 파일 경로, 파일 권한 점검 상태, 마스킹된 상태 요약.
- **UsageRecord**: `usage.jsonl`에 기록되는 단일 호출 이력(시각, 인터페이스, 모델 ID, 성공 여부, 재시도 횟수, HTTP 상태, 소요 시간, 토큰 통계).
- **TddGreenResult**: `tdd-green` 실행 결과(통과 여부, `git diff --stat`, 재시도 횟수, 소요 시간, 누적 토큰 수, 실패 시 마지막 에러 끝부분 요약).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 실제 API 키나 외부 네트워크 없이 오프라인 모의 서버 테스트 스위트 전체(`status`, `ask`, `tdd-green`, 보안 차단, 복원력, 동시성, 계약 일치, 설정 병합)가 100% 통과한다.
- **SC-002**: 민감 파일 패턴 또는 `repo_root` 외부 경로가 포함된 모든 요청은 원격 API 호출 전 100% 차단된다.
- **SC-003**: 모든 테스트 출력, JSONL 로그, 예외 메시지에서 모의 또는 실제 API 키 문자열이 0건 검출된다.
- **SC-004**: MCP 인터페이스와 Skill CLI 인터페이스가 동일 입력에 대해 100% 동일한 JSON 응답 구조와 `usage.jsonl` 스키마를 생성한다.
- **SC-005**: HTTP 429(Retry-After 포함) 및 비지원 `reasoning_effort`(400) 상황에서 정의된 재시도/폴백 후 정상 복구 또는 상한 내 명확한 실패 종료가 100% 동작한다.
- **SC-006**: `ask` 및 `tdd-green` 완료 시 파일 직접 저장이 이루어지며 에이전트 반환 페이로드에 전체 소스 코드 본문이 포함되지 않는다.
- **SC-007**: 사용자 승인 후 수행하는 실환경 스모크 검증에서 `/v1/models` 조회, 더미 TDD 태스크의 MCP/Skill 양 경로 통과, `.env.test` 전송 거부, `pre-commit` 훅 커밋 차단이 모두 확인된다.

## Assumptions

- 대상 실행 환경은 macOS(또는 POSIX 호환 환경)이며 `git` 및 Python 3 런타임이 설치되어 있다.
- 실제 NVIDIA NIM 엔드포인트는 OpenAI 호환 `/v1/models` 및 `/v1/chat/completions` 인터페이스를 제공한다.
- `agy`의 정확한 전역 스킬 경로 및 설치된 `mcp` Python SDK 버전(v1 FastMCP vs v2 MCPServer)은 `/speckit-plan` 단계에서 현재 환경을 실측해 확정한다.
- 전역 `~/.gemini/config/mcp_config.json` 수정 및 실제 외부 NVIDIA NIM API 호출은 반드시 사용자 승인 후에만 실행한다.
