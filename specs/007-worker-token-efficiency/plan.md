# Implementation Plan: 프론티어-워커 토큰 효율 극대화 및 자동 품질·무결성 개선 (`007-worker-token-efficiency`)

**Branch**: `007-worker-token-efficiency` | **Date**: 2026-12-18 | **Spec**: [spec.md](./spec.md)

## Summary

`006-token-savings-eval` 및 교차 세션 분석에서 도출된 구조적 병목(긴 맥락 턴 증가, 생성 파일 재읽기, 테스트 속임수, 벤더 종속)을 해소하기 위해 ① **배치 위임(`nim_tdd_batch` / `tdd-batch`)**, ② **무재읽기 `1KB` 구조·품질 요약 + SHA-256/통과 테스트 수/AST 보상해킹 탐지 게이트(`quality_gate.py`)**, ③ **Provider-Agnostic 프로필(`nim` 실습용 ↔ `local` 프라이빗 로컬 LLM, NVIDIA 키 도메인 격리)**, ④ **경량 지침(`GEMINI.md.template`, `SKILL.md`)**, ⑤ **수업 제시용 100k+ 배치 비교 분석 리포트 생성 킷 + 승인 기반 실측 `agy` 3-태스크 배치 A/B 교차 검증**을 TDD로 구축한다.

## Technical Context

- **Language/Version**: Python `3.12.13` (`.venv/bin/python`), `mcp 2.3.0`, `pytest 9.2.0`, `agy 1.5.32`.
- **Primary Dependencies**: Python stdlib (`ast`, `hashlib`, `re`, `json`, `urllib.parse`, `dataclasses`, `subprocess`, `time`) + existing `nim_worker` package. Zero new third-party dependencies.
- **Testing**: Strict offline TDD (`[TEST]` Red → `[IMPL]` Green) using `MockNimServer` + `tmp_path` across unit (`test_quality_gate.py`, `test_profiles.py`, `test_tdd_batch.py`, `test_token_audit.py`) and full regression (`.venv/bin/pytest -q`), followed by approval-gated live `agy` 3-task batch A/B cross-validation.
- **Constraints**: 100% backward compatibility with `nim_tdd_green` and legacy flat `config.json`; zero modification to host local LLM workers or global `~/.gemini/config/mcp_config.json`; zero secret leakage.

## Constitution Check

| Principle | Gate Requirement | Status |
|---|---|---|
| **I. TDD 필수** | 모든 신규 모듈(`quality_gate.py`, `config.py` profiles, `core.py` batch, `token_audit.py` long-ctx) 앞에 `[TEST]` Red 확인 후 `[IMPL]` 진행 | PASS |
| **II. 오프라인 모의 검증 우선** | 모든 단위·통합 테스트가 실제 API 키·외부 네트워크 없이 `MockNimServer`로 100% 통과 | PASS |
| **III. 실측 기반 설계** | 기존 `mcp_server.py`/`config.py`/`agy --output-format json` 실측 인터페이스 준수 | PASS |
| **IV. 비파괴·승인 원칙** | 실측 `agy` 3-태스크 배치 A/B 실행 전 명시적 승인 게이트 배치; 전역 설정 무변경 | PASS |
| **V. API 키·비밀 보호** | `NVIDIA_API_KEY`는 `*.nvidia.com` 외 도메인 전송 금지 + 모든 요약·리포트 마스킹 검증 | PASS |
| **VI. 외부 전송 최소화 및 실행 보안** | `local` 프로필 포함 민감 파일 차단 유지, `shell=False`, `repo_root` 격리, 테스트 SHA-256 동결 | PASS |
| **VII. 원격 장애 복원력 및 한도 절제** | 배치 크기 `1`–`10` 상한(권장 `2`–`4`), `batch_timeout_seconds=180s`(5분 캐시 TTL 안전 마진), 기존 429/5xx 백오프 유지 | PASS |
| **VIII. 무손실·멱등 초기화** | `templates/GEMINI.md.template` 및 `SKILL.md` 갱신 후 기존 `init-project.sh` 통합 테스트 100% 통과 | PASS |

## Project Structure

```text
src/nim_worker/
├── quality_gate.py               # NEW: SHA-256 test freeze, pytest pass/skip parser, AST anti-cheat, 1KB summary
├── config.py                     # EXTEND: WorkerProfile, named profiles, URL-derived is_local
├── credentials.py                # EXTEND: Domain-pinned credential loading (never send NVIDIA key to non-NIM)
├── core.py                       # EXTEND: run_tdd_batch + quality_gate integration in run_tdd_green + profile param
└── mcp_server.py                 # EXTEND: nim_tdd_batch MCP tool + optional profile param
.agents/skills/nim-worker/
├── SKILL.md                      # UPDATE: Lightweight routing & zero-re-read rules + tdd-batch command
└── scripts/nim_worker.py         # EXTEND: tdd-batch CLI subcommand + --profile flag
templates/
└── GEMINI.md.template            # UPDATE: Remove mandatory startup nim_status, prioritize nim_tdd_batch, zero re-read
scripts/
└── token_audit.py                # EXTEND: Long-context 100k+ batch 3-way comparison + Markdown classroom report
tests/unit/
├── test_quality_gate.py          # NEW [TEST]
├── test_profiles.py              # NEW [TEST]
├── test_tdd_batch.py             # NEW [TEST]
└── test_token_audit.py           # EXTEND [TEST]
specs/007-worker-token-efficiency/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md, contracts/worker-efficiency-contract.md, tasks.md
└── efficiency-benchmark-report.md # Final classroom-ready comparison report
```

## Complexity Tracking

> No Constitution Check violations; table intentionally empty.
