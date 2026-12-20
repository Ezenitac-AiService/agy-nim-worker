# Implementation Plan: 최소형 읽기 전용 탐색·로그 요약 서브에이전트 (`009-readonly-scout`)

**Branch**: `009-readonly-scout` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

## Summary

외부 pip 의존성 `0개`(Python 3.11+ stdlib 전용)의 읽기 전용 탐색·로그 요약 Skill(`.agents/skills/readonly-scout/`)을 TDD로 구축하고, `glob`/`rg`/`read_lines` 자율 도구 루프, `log_extract` 중복 축약·에러 앵커 전처리, 단일 `120s` wall-clock 예산(`LOCK_NB` 폴링 `<=15s`), OWASP 보안 통제(`NoRedirectHandler`, `rg --` + `file_glob` 검증, 시크릿 스크러빙, 난수 nonce 래핑), `local`/`nim-cloud` 엄격 분리(무폴백), 6과제 A/B 평가 시트를 완성한다. 이어서 v0.2 경량 MCP 어댑터(`mcp/readonly_scout_server.py`)를 기존 `.venv`(`mcp 2.3.0`)로 오프라인 단위 테스트까지 구현한다(전역 `mcp_config.json` 등록은 A/B Go 판정 후 사용자 승인으로 실행).

## Technical Context

- **v0.1 Skill**: Python 3.11+ stdlib only (`urllib.request`, `fcntl`, `subprocess`, `secrets`, `ipaddress`, `hashlib`, `json`, `re`, `pathlib`, `time`, `argparse`).
- **v0.2 Adapter**: Existing `.venv` (`mcp 2.3.0`, `MCPServer`, `asyncio.to_thread`, `mcp.run(transport="stdio")`).
- **Testing**: Offline TDD (`tests/unit/test_scout_offline.py` + `tests/unit/test_scout_mcp_adapter.py`) with local mock HTTP server + `tmp_path`, zero real API keys or network calls.
- **Isolation**: Does NOT touch `templates/GEMINI.md.template`, `src/nim_worker/`, or global `~/.gemini/config/mcp_config.json`.

## Constitution Check (`v1.2.1`)

| Principle | Gate Requirement | Status |
|---|---|---|
| **I. TDD 필수** | `test_scout_offline.py`·`test_scout_mcp_adapter.py` `[TEST]` Red 선행 후 구현 | PASS |
| **II. 오프라인 모의 검증 우선** | 모의 HTTP 서버 + `tmp_path`로 100% 오프라인 통과 | PASS |
| **III. 실측 기반 설계** | 설치된 `mcp 2.3.0` `MCPServer`·`list_tools()`·`run(transport="stdio")` 실측 준수 | PASS |
| **IV. 비파괴·승인 원칙** | 전역 `mcp_config.json` 등록 및 외부 API 호출은 A/B Go 후 승인 게이트 | PASS |
| **V. API 키·비밀 보호** | `0600` 거부, `usage.jsonl` 키/원문 미기록, `type(exc).__name__` 마스킹 | PASS |
| **VI. 외부 전송 최소화 및 실행 보안** | `allow_external_send` 옵트인, 시크릿 정규식 스크러빙, `rg --`/`file_glob` 검증, `NoRedirectHandler` | PASS |
| **VII. 원격 장애 복원력** | 단일 `120s` 예산, `LOCK_NB` `<=15s`, `429`/`5xx` 최대 2회 `Retry-After` | PASS |
| **IX. 컨텍스트·토큰 규율** | `max_tokens=800` 짧은 근거 요약, `status` 의무 호출 금지 | PASS |
| **XI. 프로필 및 도메인 격리** | `local`(loopback / RFC 1918 옵트인, `169.254.0.0/16` 차단) vs `nim-cloud` 무폴백 분리 | PASS |

## Project Structure

```text
config.example.json                                    # local / nim-cloud separated example
.agents/skills/readonly-scout/
├── SKILL.md                                           # Concise Agent Skills doc (<120 lines)
└── scripts/
    ├── security.py                                    # Path confinement, URL/CIDR check, secret scrub, nonce, NoRedirect
    ├── tools.py                                       # glob, rg, read_lines, log_extract
    └── scout.py                                       # Pure run_explore/run_log_summary/run_status + CLI + budget loop
mcp/
└── readonly_scout_server.py                           # v0.2 thin MCPServer adapter (asyncio.to_thread, ~68 lines)
benchmarks/
└── ab_tasks.md                                        # 6-task A/B evaluation sheet (Go/Pivot/Kill rubric)
tests/unit/
├── test_scout_offline.py                              # NEW [TEST] v0.1 offline security/budget/loop/log tests
└── test_scout_mcp_adapter.py                          # NEW [TEST] v0.2 MCP schema/non-blocking/masking/stdout tests
```

## Complexity Tracking

> No Constitution Check violations; table intentionally empty.
