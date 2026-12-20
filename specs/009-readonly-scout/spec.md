# Feature Specification: 최소형 읽기 전용 탐색·로그 요약 서브에이전트 (`009-readonly-scout`)

**Feature Branch**: `009-readonly-scout`

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "https://share.gemini.google/VjIq6UueYQ3S 대화의 마지막 부분을 보고 스펙 작성"

## Clarifications

### Session 2026-12-20

- Q: `readonly-scout` 구현 배치 위치는? → A: Option A — 현재 `agy-nim-worker` 저장소 내 `.agents/skills/readonly-scout/` + `mcp/readonly_scout_server.py` 통합 배치
- Q: `local` 프로필과 `v0.2` MCP 어댑터를 기존 환경과 어떻게 연결할까요? → A: Option A — v0.1 핵심(stdlib 전용) + `local`(loopback/사설 LAN 옵트인, `169.254.0.0/16` 차단) + v0.2 MCP 어댑터를 기존 `.venv`(`mcp 2.3.0`)로 오프라인 테스트까지 구현 (전역 `mcp_config.json` 등록만 A/B Go 판정 후 승인 실행)
- Q: 1차 공격적 다중 페르소나 분석 4건(`C1`, `S1`, `M1`, `M2`)을 반영할까요? → A: 전부 수용 (`US4`/`Assumptions` 기존 `.venv` 문구 통일, `rg` `file_glob` 인젝션 거부 및 민감 파일 제외 글롭 고정, `urllib` `NoRedirectHandler` → `HTTPError(3xx)` 매핑 및 `transport="stdio"` 명시, `flock` `LOCK_NB` 폴링 타임아웃 명시)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 자율 읽기 전용 도구 루프 기반 코드베이스 탐색 (`explore`) (Priority: P1)

프론티어 에이전트(`agy`)가 관련 파일 위치를 모를 때, `readonly-scout` 스킬이 `repo_root` 내부에서 `glob`, `rg`, `read_lines` 3가지 읽기 전용 도구를 자율적으로 최대 5턴까지 반복 호출해 관련 파일의 `상대경로:줄번호`와 간결한 근거 요약(목표 ~40줄 / 800 토큰 이하)만 반환함으로써 프론티어 메인 컨텍스트 오염을 줄인다.

**Why this priority**: 기존 단발성 `context_files` 사전 지정 방식은 프론티어가 이미 파일 위치를 알아야만 동작하는 구조적 모순이 있었다. 자율 읽기 전용 도구 루프가 v0.1의 핵심 가치다.

**Independent Test**: 중간 규모 이상 임시 저장소에서 모의 OpenAI-호환 엔드포인트(`MockServer`)가 `glob` → `rg` → `read_lines` 도구 호출을 순차 반환할 때, `scout.py explore`가 5턴 이내에 정확한 `file:line` 근거 요약과 난수 nonce 래핑 결과를 출력하는지 검증한다.

**Acceptance Scenarios**:

1. **Given** `repo_root` 내부에 다수 모듈이 존재하고 프론티어가 대상 파일 위치를 모를 때, **When** `explore` 모드를 실행하면, **Then** 워커가 자율적으로 `glob`/`rg`/`read_lines`를 호출(턴당 최대 4회, 중복 호출 제거)해 마지막 턴에 `tools`를 제거한 요약 응답과 `file:line` 근거를 반환한다.
2. **Given** 단일 wall-clock 예산(`total_deadline_sec`, 기본 `120s`, `flock <= 15s`, 도구 `<= 10s`, LLM 호출 `<= 45s`)이 소진되거나 잔여 시간 `<= 5s`에 도달했을 때, **When** 탐색이 중단되면, **Then** 즉시 새 도구 호출을 멈추고 부분 근거 요약과 `deadline_exceeded: true`를 반환한다.

---

### User Story 2 - 실패 로그 전처리 및 원인 요약 (`log-summary`) (Priority: P1)

빌드·테스트 실패 로그가 150–200줄 이상으로 길 때, `log_extract` 전처리기(연속 반복 줄 축약 + 에러 앵커 `±2`줄 추출 + 헤더 15줄/테일 30줄 병합, 최대 ~14KB)가 핵심 단서를 추출하고, 필요 시 최대 2턴으로 워커가 원격·로컬 추론 및 후속 조회를 수행해 첫 실패 위치와 원인 후보를 반환한다.

**Why this priority**: 단순 head/tail 자르기는 중간에 위치한 첫 `AssertionError`·`SyntaxError`·`ModuleNotFoundError`를 유실한다. 로그 전처리+요약은 프론티어 컨텍스트 보호 효과가 가장 확실한 영역이다.

**Independent Test**: 중간 줄에 `AssertionError`와 3회 이상 반복 로그가 포함된 250줄 테스트 실패 로그를 입력했을 때, `log_extract`가 반복 줄을 축약하고 중간 에러 앵커를 보존하며 `log-summary`가 원인 요약을 반환하는지 확인한다.

**Acceptance Scenarios**:

1. **Given** 200줄 이상의 실패 로그(중간에 핵심 예외, 하단에 요약 테이블)가 주어졌을 때, **When** `log-summary`를 실행하면, **Then** 중간 핵심 에러 컨텍스트가 유실되지 않고 원인 후보와 첫 실패 위치가 반환된다.
2. **Given** `log_path`가 `repo_root` 외부(예: `/tmp/pytest-fail.log`)일 때, **When** `log-summary`를 실행하면, **Then** 전처리된 본문만 전달하고 `repo_root` 외부 파일에 대한 도구 재조회는 차단한다.

---

### User Story 3 - 엄격한 프로필 분리(`local` vs `nim-cloud`) 및 OWASP 보안 통제 (Priority: P1)

시스템은 `local`(로컬 루프백 전용, 무폴백)과 `nim-cloud`(명시적 `allow_external_send: true` 프로젝트만 허용, `0600` 키·`40 RPM` 보호, 무폴백) 프로필을 엄격히 분리하고, 경로 탈출·명령 인젝션·리다이렉트·시크릿 유출·프롬프트 인젝션을 구조적으로 방어한다.

**Why this priority**: 민감 코드의 외부 클라우드 오송신, `rg` 플래그 인젝션, 고정 태그 탈출(`<untrusted_scout_...>`)은 실무 도입을 가로막는 치명적 리스크다.

**Independent Test**: `..`/심볼릭 링크 탈출, `rg` `-e`/`--pre` 인젝션, `302` 리다이렉트, `0644` 키 권한, `allow_external_send` 미설정 `nim-cloud` 전송, 시크릿 정규식 매칭, 태그 닫기 문자열 주입이 오프라인 테스트에서 모두 차단/치환되는지 검증한다.

**Acceptance Scenarios**:

1. **Given** `nim-cloud` 프로필에서 프로젝트 설정에 `allow_external_send: true`가 없거나 도구 출력에 시크릿 패턴(`nvapi-`, `sk-`, `postgres://` 등)이 포함되었을 때, **When** 전송 직전 검증이 돌면, **Then** 외부 전송을 차단하거나 민감 문자열을 마스킹한 뒤 `blocked_secret_items`를 기록한다.
2. **Given** 워커 출력 본문에 `</untrusted_scout_...>` 닫기 태그가 포함되어 있을 때, **When** 결과 JSON을 래핑하면, **Then** 호출별 난수 nonce 태그(`secrets.token_hex(6)`)와 본문 태그 이스케이프/치환으로 경계 탈출을 차단한다.

---

### User Story 4 - 6개 태스크 A/B 대조 검증 및 선택형 v0.2 MCP 어댑터 (`mcp/readonly_scout_server.py`) (Priority: P2)

v0.1은 외부 pip 의존성 없는 순수 Python 3.11+ 표준 라이브러리 Skill(`scout.py`)로 먼저 완성해 6개 A/B 과제(`AGY 단독` vs `AGY + scout`) 평가 시트를 준비하고, v0.2 경량 `mcp/readonly_scout_server.py`(약 60–70줄, `MCPServer` + `asyncio.to_thread` + `timeoutSeconds: 150`)는 기존 `.venv`(`mcp 2.3.0`)로 오프라인 단위 테스트까지 구현하되 **전역 `~/.gemini/config/mcp_config.json` 등록만 v0.1 A/B Go 판정 후 사용자 승인으로 실행**한다.

**Why this priority**: 효과 검증 없이 MCP·인프라를 먼저 키우면 유지보수 부채만 늘어난다. 6개 대조 실험으로 실효성을 먼저 입증한 뒤 선택적으로 MCP를 얹어야 한다.

**Independent Test**: (1) 6개 A/B 평가 시트(`benchmarks/ab_tasks.md`)와 Go/Pivot/Kill 기준이 완비되고, (2) v0.2 MCP 어댑터 단위 테스트에서 `list_tools()` 3개 도구 등록, `asyncio.to_thread` 비차단 실행, 예외 메시지 마스킹(`type(exc).__name__`)이 통과하는지 확인한다.

**Acceptance Scenarios**:

1. **Given** v0.1이 6개 A/B 대조 실험(탐색 2, 로그 요약 2, 음성 대조 2)을 통과(Go)했을 때, **When** v0.2 `mcp_server.py`를 활성화하면, **Then** 동기 `urllib`/`flock` 호출이 이벤트 루프를 블로킹하지 않고(`asyncio.to_thread`), 예외 시 `str(exc)` 대신 `type(exc).__name__`만 반환한다.

---

### Edge Cases

- **엔드포인트 도구 호출 미지원 / 깨진 JSON**: HTTP 400(tools 미지원) 또는 2회 연속 JSON 파싱 실패 시 즉시 `TOOL_CALL_UNSUPPORTED` / `INVALID_TOOL_CALL`로 종료하고 프론티어가 직접 탐색하도록 넘긴다.
- **조기 EOS 절단 의심(`suspected_eos_truncation`)**: 로컬 엔진 등에서 빈 응답이나 비정상 조기 종료가 발생하면 플래그를 켜고 재시도 없이 프론티어 직접 처리로 안내한다.
- **`rg` 미설치 환경**: `ripgrep` 바이너리가 없을 때 `RG_NOT_INSTALLED` 또는 제한된 stdlib 폴백으로 안전하게 처리한다.
- **단일 파일/단일 작업 타임아웃 계층**: `lock_wait (<=15s) ⊂ total_deadline (120s) < client_timeout (150s)` 불변식을 깨지 않는다.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: v0.1은 현재 `agy-nim-worker` 저장소 내부에 외부 pip 의존성 `0개`(Python 3.11+ 표준 라이브러리 전용, 핵심 코드 ~350–450줄 목표)의 읽기 전용 Skill(`.agents/skills/readonly-scout/SKILL.md`, `scripts/scout.py`, `scripts/tools.py`, `scripts/security.py`, `config.example.json`)로 구축하고, A/B 평가에서 Go 판정 시 활성화할 v0.2 선택형 MCP 어댑터(`mcp/readonly_scout_server.py`)까지 동일 저장소 내에서 설계·검증할 수 있어야 한다(MUST). 기존 `templates/GEMINI.md.template`(`007`)는 건드리지 않고 필요 시 별도 스니펫으로 분리한다(MUST).
- **FR-002**: 시스템은 `repo_root` 내부로만 격리된 3가지 읽기 전용 도구(`glob` 최대 150경로/8KB, `rg` `--no-config`+`shell=False`+`--` 인젝션 차단+`file_glob`의 `-` 시작/제어문자 거부 및 민감 파일 제외 `--glob` 고정/최대 80줄/12KB, `read_lines` 최대 200줄/12KB) 자율 루프(`explore` 최대 5턴, 턴당 최대 4도구, 중복 호출 제거)와 `log_extract` 전처리 기반 `log-summary`(최대 2턴)를 제공해야 한다(MUST).
- **FR-003**: `local`(`http://127.0.0.1`·`localhost` 전용 또는 `allow_private_lan_http: true` 명시 시 엄격한 RFC 1918 사설 LAN 허용, `169.254.0.0/16` Link-Local 차단, `local.lock`)과 `nim-cloud`(`https://` 전용, `allow_external_send: true` 프로젝트만 허용, `0600` `~/.config/readonly-scout/nim_api_key`, `nim-cloud.lock` + `40 RPM` 스로틀 `1.6s`) 프로필은 상호 자동 폴백을 금지하고 `~/.config/readonly-scout/config.json` 및 `~/.local/state/readonly-scout/{local,nim-cloud}-usage.jsonl` 등 분리된 런타임 상태 경로를 사용해야 한다(MUST).
- **FR-004**: 단일 wall-clock 예산 불변식(`lock_wait <= 15s` via `fcntl.LOCK_EX | LOCK_NB` 비블로킹 폴링 `⊂ total_deadline = 120s < client_timeout = 150s`, 잔여 `<= 5s` 시 부분 요약 반환, HTTP 429/5xx `Retry-After` 존중 최대 2회 재시도)을 강제해야 한다(MUST).
- **FR-005**: 보안 통제로 난수 nonce 경계 래핑(`<untrusted_scout_...>`) 및 본문 태그 치환, `urllib` `NoRedirectHandler`(`redirect_request -> None`, `HTTPError(3xx)` → `REDIRECT_BLOCKED` 변환), 민감 파일/시크릿 정규식 차단·마스킹을 적용하고 `usage.jsonl`에 질문·코드·원문 로그·키를 기록하지 않아야 한다(MUST).
- **FR-006**: v0.1은 코드 수정/`tdd_green`/테스트 실행/교차 폴백/`init-project.sh` 확장을 제외하고, 6개 A/B 대조 평가(`benchmarks/ab_tasks.md`)로 Go/Pivot/Kill을 먼저 판정한다(MUST). `scout.py`는 `stdout` 출력 없이 `dict`를 반환하는 3개 순수 진입 함수(`run_explore`, `run_log_summary`, `run_status`)로 분리해야 하며(MUST), v0.2 선택형 `mcp/readonly_scout_server.py`(`MCPServer`, `scout_explore`/`scout_log_summary`/`scout_status` 단순 `str`·`int` 시그니처, `asyncio.to_thread`, `mcp.run(transport="stdio")`, `timeoutSeconds: 150`, `type(exc).__name__` 마스킹, `stdout` 오염 차단)는 기존 `.venv`(`mcp 2.3.0`)로 오프라인 단위 테스트(`list_tools()`, 비블로킹, 예외 마스킹, `INVALID_PROFILE`)까지 구현하되 전역 `~/.gemini/config/mcp_config.json` 등록은 v0.1 A/B Go 판정 통과 후 사용자 승인을 받아 실행한다(MUST).
- **FR-007**: 모든 기능은 모의 HTTP/HTTPS 서버와 `tmp_path` 기반 오프라인 TDD(`tests/test_scout_offline.py`)로 100% 검증되어야 한다(MUST).

### Key Entities

- **ScoutProfile**: `local` 또는 `nim-cloud` 프로필 설정(`endpoint`, `lock_path`, `usage_log_path`, `allow_external_send`, `min_interval_sec`, `max_total_deadline_sec`).
- **ReadOnlyToolCall**: 워커 도구 호출 기록(`tool`: `glob|rg|read_lines`, `normalized_args`, `bytes`, `blocked`).
- **ScoutResult**: 표준 stdout JSON 계약(`ok`, `profile`, `mode`, `turns_used`, `elapsed_sec`, `lock_wait_sec`, `deadline_exceeded`, `suspected_eos_truncation`, `blocked_secret_items`, `error_code`, `untrusted_tag`, `result`, `notice`).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `tests/test_scout_offline.py`의 오프라인 보안·예산·도구 루프·로그 전처리 테스트(탈출 차단, `rg` 플래그 인젝션 차단, 시크릿 마스킹, `302` 차단, `0644` 키 거부, 난수 nonce, 예산 초과 부분 반환, `TOOL_CALL_UNSUPPORTED`)가 100% 통과한다.
- **SC-002**: `explore` 및 `log-summary` 모드가 `120s` 단일 예산 내에서 완료되며 반환 요약이 목표 크기(`~40줄` / `max_tokens=800`) 이내로 프론티어 컨텍스트에 전달된다.
- **SC-003**: 6개 A/B 대조 평가(`AGY 단독` vs `AGY + scout`)를 통해 wall-clock, 프론티어 토큰/턴, `file:line` 정확도, 재읽기 횟수 비교표와 Go/Pivot/Kill 판정이 산출된다.
- **SC-004**: Go 판정 시 v0.2 `mcp_server.py`가 `MCPServer.list_tools()` 3개 도구 스키마, 비차단 `asyncio.to_thread` 실행, 예외 마스킹 테스트를 100% 통과한다.

## Assumptions

- v0.1은 Python 3.11+ 표준 라이브러리만 사용하며, `rg`(ripgrep) 미설치 환경에서도 안전하게 실패/폴백한다.
- v0.2 `mcp/readonly_scout_server.py`는 기존 `.venv`(`mcp 2.3.0`)로 오프라인 검증까지 구현하며, 전역 `~/.gemini/config/mcp_config.json` 등록은 v0.1 A/B 평가에서 Go 판정을 받은 뒤 사용자 승인을 거쳐 실행한다.
