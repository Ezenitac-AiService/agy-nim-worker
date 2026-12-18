<!--
Sync Impact Report
- Version change: 1.0.0 -> 1.1.0
- Modified principles: None (Principles I-VII preserved unchanged)
- Added sections: Principle VIII. 무손실·멱등 초기화
- Removed sections: None
- Follow-up TODOs: None
-->
# agy-nim-worker Constitution

## Core Principles

### I. TDD 필수 (NON-NEGOTIABLE)

모든 코드 및 스크립트 구현 태스크 앞에는 반드시 실패하는 테스트 태스크(`[TEST]`)를 먼저 배치해야 한다(MUST).
실제 테스트 실패(Red)를 실행으로 확인한 뒤에만 구현 태스크(`[IMPL]`)를 진행해야 하며(MUST),
테스트가 통과하지 않은 상태에서 완료를 선언해서는 안 된다(MUST NOT).

**Rationale**: Red-Green-Refactor 사이클을 강제해 회귀와 미검증 구현을 방지하고 모든 변경의 검증 가능성을 보장한다.

### II. 오프라인 모의 검증 우선

실제 `NVIDIA_API_KEY`나 외부 네트워크 없이도 단위·통합 테스트가 끝까지 실행되도록
모의 HTTP/HTTPS 서버(`/v1/models`, `/v1/chat/completions`)와 임시 디렉터리로 검증해야 한다(MUST).

**Rationale**: 외부 API 비용, 네트워크 상태, 실제 자격 증명에 의존하지 않고도 결정적이고 반복 가능한 테스트 실행을 보장한다.

### III. 실측 기반 설계

CLI 플래그, Python 패키지 API(`mcp` SDK 버전 등), `agy`의 스킬/MCP 설정 경로,
실제 사용 가능한 NIM 모델 ID와 파라미터 지원 여부는 추측으로 고정해서는 안 된다(MUST NOT).
반드시 현재 실행 환경, 공식 문서, 그리고 사용자 승인 후 수행한 `/v1/models` 조회 결과로 실측 확인해야 한다(MUST).

**Rationale**: 가정에 기반한 설계로 인한 인터페이스 불일치, 미지원 파라미터 오류, 잘못된 경로 참조를 사전에 차단한다.

### IV. 비파괴·승인 원칙

전역 설정(`~/.gemini/config/mcp_config.json`) 수정과 실제 외부 NVIDIA NIM API 호출은
반드시 기존 상태 백업, 변경 요약, 전송 대상 파일 목록을 제시하고 사용자 승인을 받은 뒤 실행해야 한다(MUST).
기존 설정 파일에 등록된 다른 MCP 서버 항목은 수정하거나 삭제해서는 안 된다(MUST NOT).

**Rationale**: 기존 로컬 LLM 워커 및 사용자 전역 환경과의 완전한 분리를 유지하고, 의도치 않은 외부 데이터 전송이나 설정 손상을 방지한다.

### V. API 키·비밀 보호

`NVIDIA_API_KEY` 등 인증 토큰은 소스 코드, Git 저장소, `mcp_config.json` 평문,
로그(JSONL 및 표준출력), 프론티어 에이전트 컨텍스트에 노출해서는 안 된다(MUST NOT).
인증 토큰은 환경 변수 또는 권한 `0600`의 시크릿 파일(`~/.config/nim-worker/api_key`)에서만 읽어야 하며(MUST),
에러 메시지 및 로그 출력 시 반드시 마스킹해야 한다(MUST).

**Rationale**: 자격 증명의 우발적 저장, 로깅, 컨텍스트 유출 경로를 원천 차단한다.

### VI. 외부 전송 최소화 및 실행 보안

원격 NIM 전송 전 민감 파일 패턴(`.env*`, `*.pem`, `*.key`, `*secret*`, `*credential*`, `id_rsa*` 등)을
기본 차단 목록으로 검사해 거부해야 하며(MUST), `repo_root` 외부 경로(`..`, 외부 절대경로, 심볼릭 링크 탈출)를 차단해야 한다(MUST).
테스트 실행 명령은 화이트리스트 기반, shell 비사용(`shell=False` 우선), 타임아웃 강제를 기본으로 해야 한다(MUST).

**Rationale**: 민감 파일의 외부 유출과 경로 탈출, 명령 인젝션, 프로세스 무한 대기를 방지한다.

### VII. 원격 장애 복원력 및 한도 절제

HTTP 429(레이트 리밋), 5xx 서버 오류, 타임아웃 발생 시 `Retry-After` 헤더를 존중하는
제한된 지수 백오프 후 명확한 실패 요약과 함께 중단해야 한다(MUST).
무한 재시도는 금지한다(MUST NOT).

**Rationale**: 원격 서비스 장애 시 재시도 폭주, 과도한 지연, API 할당량 소진을 방지한다.

### VIII. 무손실·멱등 초기화

`init-project.sh`는 대상 프로젝트의 기존 파일(`GEMINI.md`, `constitution.md`, `pre-commit` 훅, `.gitignore`,
기존 스킬 등)을 사용자 승인 없이 덮어쓰지 않고 보존해야 한다(MUST).
충돌 발생 시 원본을 수정하지 않은 채 병합용 참조 파일과 안내를 생성해야 하며(MUST),
동일한 프로젝트에 여러 번 실행해도 중복 라인이나 의도치 않은 변경을 만들지 않는 멱등성을 보장해야 한다(MUST).

**Rationale**: 기존 프로젝트의 규칙·훅·커스터마이징 손실을 방지하고 반복 실행 시에도 예측 가능하고 안전한 초기화를 보장한다.

## 프로젝트 범위 및 격리 제약

이 저장소는 기존 로컬 LLM 워커와 완전히 분리된 Antigravity(`agy`) 단독용 NVIDIA NIM 원격 워커(MCP 및 Skill) 환경을
구축하고 검증하는 독립 프로젝트다. 기존 로컬 LLM 워커의 설정, 코드, 런타임 상태를 변경하거나 이에 의존해서는 안 된다(MUST NOT).
모든 파일 접근은 검증된 `repo_root` 내부로 제한되며, 전역 `agy` 설정 변경은 명시적 승인 게이트를 통과한 경우에만 허용된다(MUST).

## 개발 워크플로우 및 품질 게이트

- **작업 순서**: 사양 정의(`/speckit-specify`) -> 계획 수립(`/speckit-plan`) -> 태스크 분해(`/speckit-tasks`) -> `[TEST]`(Red 확인) -> `[IMPL]`(Green 확인) 순서를 준수한다(MUST).
- **오프라인 게이트**: 모든 기능 PR 및 작업 완료 보고 전, 오프라인 모의 서버 기반 전체 테스트 스위트가 통과해야 한다(MUST).
- **보안 게이트**: 시크릿 마스킹, 민감 파일 차단, `repo_root` 탈출 차단, `shell=False` 및 타임아웃 정책이 테스트로 검증되어야 한다(MUST).

## Governance

- 본 헌법은 이 저장소의 다른 모든 개발 관행, 계획, 태스크, 구현 규칙보다 우선한다(MUST).
- 헌법의 개정은 변경 사유, 영향 범위, 버전 증가 근거(Semantic Versioning: MAJOR / MINOR / PATCH)를 문서화하고 사용자 승인을 거쳐 수행한다(MUST).
- 모든 사양(`/speckit-specify`), 계획(`/speckit-plan`), 태스크(`/speckit-tasks`), 구현(`/speckit-implement`) 단계는 본 헌법 원칙 준수 여부를 검증해야 한다(MUST).

**Version**: 1.1.0 | **Ratified**: 2026-12-18 | **Last Amended**: 2026-12-18
