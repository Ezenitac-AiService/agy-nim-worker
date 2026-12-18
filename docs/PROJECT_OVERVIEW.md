# 프로젝트 설명 및 아키텍처 개요 (`PROJECT_OVERVIEW`)

본 문서는 `agy-nim-worker`의 설계 원칙, 모듈 구성, 이중 인터페이스 계약, 초기화 자동화 구조, 보안 경계를 설명합니다.

---

## 1. 설계 목표와 독립성 경계

- **완전 분리 구조**: 기존 로컬 LLM 워커(`127.0.0.1:8080`, Ollama, llama.cpp, Strata 등)와 어떠한 설정·코드·런타임도 공유하지 않습니다.
- **오프라인 검증 우선**: `http.server.ThreadingHTTPServer` 기반 로컬 모의 서버(`tests/integration/mock_nim_server.py`)와 임시 디렉터리만으로 API 키나 외부 네트워크 없이 모든 단위·통합·계약·E2E 테스트가 실행됩니다.
- **단일 코어 이중 인터페이스**: stdio MCP 서버(`nim-worker`)와 AGY Skill CLI(`.agents/skills/nim-worker/scripts/nim_worker.py`)가 동일한 `src/nim_worker/core.py`를 공유해 100% 동일한 보안 차단, JSON 스키마, `usage.jsonl` 로그 형식을 보장합니다.

---

## 2. `src/nim_worker/` 모듈별 책임

| 모듈 | 주요 책임 |
|---|---|
| `config.py` | 기본값 → `~/.config/nim-worker/config.json` → 환경 변수(`NIM_BASE_URL`, `NIM_MODEL`, `NIM_TIMEOUT_SECONDS`, `NIM_MIN_INTERVAL_SECONDS`) 우선순위 로드 및 HTTPS/로컬호스트 URL 검증 |
| `credentials.py` | `NVIDIA_API_KEY` 환경 변수 → `~/.config/nim-worker/api_key` 순서 로드, `0600` 초과 권한 즉시 거부(`chmod 600` 안내), 전역 시크릿 마스킹(`***REDACTED***`) |
| `security.py` | `repo_root` 외부 탈출(`..`, 절대경로, 심볼릭 링크) 차단, 민감 패턴(`.env*`, `*.pem`, `*.key`, `*secret*`, `*credential*`, `id_rsa*` 및 심볼릭 링크 대상) 차단, 단일 마크다운 코드 펜스 제거, `test_command` 화이트리스트 + 안전 플래그 검증(`shell=False`) |
| `throttle.py` | `~/.local/state/nim-worker/throttle.lock`에 대한 짧은 `fcntl.flock` 슬롯 예약(기본 `2.0초`, 40 RPM 보호). 락 점유 직후 해제하고 실제 대기·HTTP I/O·`Retry-After` 백오프는 락 밖에서 수행 |
| `client.py` | OpenAI 호환 `/v1/models`, `/v1/chat/completions` 클라이언트. HTTP 429/5xx `Retry-After` 존중 지수 백오프+지터(최대 3회), 2단계 HTTP 400 폴백(`reasoning_effort` 우선 제거 → `chat_template_kwargs` 제거) |
| `usage_log.py` | `~/.local/state/nim-worker/usage.jsonl`에 `flock` 기반 원자적 append 기록. API 키·프롬프트 원문·소스 코드는 절대 기록하지 않음 |
| `core.py` | `run_status`, `run_ask`, `run_tdd_green` (`context_files`, `max_tokens`, `reasoning_effort`↔`enable_thinking` 매핑, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH` `repo_root` 보완, `target_file` 한정 `git diff --stat`) |
| `mcp_server.py` | `mcp` SDK v2(`MCPServer`) / v1(`FastMCP`) 호환 어댑터, `stderr` 전용 로깅(JSON-RPC `stdout` 무오염), 3종 도구(`nim_status`, `nim_ask`, `nim_tdd_green`) 제공 |
| `mcp_register.py` | `~/.gemini/config/mcp_config.json` 타임스탬프 백업 후 비파괴 병합(빈 0바이트 파일 초기화, 파손 JSON 안전 중단, 타 서버 항목 보존, API 키 평문 미기재) |

---

## 3. 새 프로젝트 초기화 자동화 (`scripts/init-project.sh` & `init_helper.py`)

- **무손실·멱등 원칙 (헌법 VIII)**: 기존 파일(`GEMINI.md`, `.specify/memory/constitution.md`, `.git/hooks/pre-commit`)은 절대 덮어쓰지 않고 `.nim-worker-init/<file>.proposed`와 `MERGE_GUIDE.md`(`unified_diff`)로 병합 가이드를 제공합니다.
- **경로·인젝션 안전**: `set -Eeuo pipefail`, `IFS=$'\n\t'`, `mktemp`+`trap`, Python `os.path.realpath()` 기반 위험 경로(`/`, `$HOME`, 본체 저장소, `~/.config/*`, `~/.gemini/*`) 차단, 리터럴 치환(raw `sed`/`eval` 미사용).
- **Git 훅 및 Skill 모드**: `core.hooksPath`(`--local`/`--global`) 감지 시 Husky 등 기존 훅 매니저 보존, `--skill-mode copy|symlink|skip` 및 깨진 심볼릭 링크(`-L || -e`) 보존, `--local-only` 시 `.git/info/exclude` 마커 블록 멱등 추가.

---

## 4. 8대 헌법 원칙 (거버넌스 요약)

1. **TDD 필수**: 모든 `[IMPL]` 앞 `[TEST]` 실패(Red) 선행 확인
2. **오프라인 모의 검증 우선**: API 키·네트워크 없이 전체 테스트 통과
3. **실측 기반 설계**: SDK 버전(`mcp 2.3.0`), `agy` 경로, NIM 모델 ID 실측 확인
4. **비파괴·승인 원칙**: 전역 설정 수정 및 외부 API 호출 전 백업·요약·승인 필수
5. **API 키·비밀 보호**: 평문 저장·출력·로그 노출 금지, `0600` 강제 및 마스킹
6. **외부 전송 최소화 및 실행 보안**: 민감 파일/경로 탈출 차단, 화이트리스트·`shell=False`·타임아웃
7. **원격 장애 복원력 및 한도 절제**: `Retry-After` 제한 백오프, 무한 재시도 금지
8. **무손실·멱등 초기화**: 기존 파일 보존, 스테이징 병합 안내, 반복 실행 시 중복 0건
