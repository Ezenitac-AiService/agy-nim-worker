# Implementation Plan: 다중 모델 1차 스크리닝 및 긴 코드·대용량 컨텍스트 심층 평가

**Branch**: `004-deep-model-eval` | **Date**: 2026-12-18 | **Spec**: [spec.md](./spec.md)

## Summary

먼저 `worker_core` (`client.py`, `core.py`), `mcp_server.py`, Skill CLI (`scripts/nim_worker.py`)에 선택적 `context_files`, `max_tokens`, `reasoning_effort`↔`enable_thinking` 매핑(`reasoning_fallback` 추적)을 **오프라인 TDD**로 추가한다. 이어서 사용자 승인 후 `/Users/dev/DEV/nim-pilot-app/case-04-deep-eval/`에 Stage 1 순차 스크리닝(`>= 2.5초`, 최대 3회 `tdd-green`)으로 기존 선정 모델 2종 포함 **Top 5 후보**를 추린 뒤, Stage 2에서 기본·긴 코드(`~120+ lines`)·대용량 컨텍스트(`~10-15KB`) 및 추론/비추론 모드 비교 심층 평가를 수행하고 [deep-eval-report.md](./deep-eval-report.md)를 산출한다.

## Technical Context

**Language/Version**: Python `3.12.13` (`.venv/bin/python`).
**Primary Dependencies**: `nim_worker` (`client.py`, `core.py`, `mcp_server.py`), `scripts/audit_quality.py`, `scripts/init-project.sh`, `pytest 9.2.0`.
**Storage**: Persistent evaluation artifacts under `/Users/dev/DEV/nim-pilot-app/case-04-deep-eval/` + `specs/004-deep-model-eval/deep-eval-report.md`.
**Testing**: Offline TDD (`tests/unit/test_client.py`, `tests/integration/test_core_tdd_green.py`, `tests/contract/test_mcp_skill_parity.py`) before any live NIM calls.
**Target Platform**: macOS (`darwin` aarch64), live `https://integrate.api.nvidia.com/v1`.
**Constraints**: Explicit user approval required before Stage 1 / Stage 2 live API calls; zero secret leakage.

## Constitution Check

| Principle | Gate Requirement | Status | Verification Strategy |
|---|---|---|---|
| **I. TDD 필수** | `worker_core` 확장 전 `[TEST]` Red 확인 | PASS | `test_client.py`, `test_core_tdd_green.py`, `test_mcp_skill_parity.py` 선행 추가 |
| **II. 오프라인 모의 검증 우선** | 모의 서버로 신규 인자·매핑·차단 검증 | PASS | `MockNimServer` 기반 전체 회귀 통과 후 승인 요청 |
| **IV. 비파괴·승인 원칙** | 외부 디렉터리 및 실 API 호출 전 승인 게이트 | PASS | `tasks.md`에 승인 체크포인트 배치 |
| **V. API 키·비밀 보호** | `context_files` 민감 파일 차단 및 시크릿 비노출 | PASS | `validate_context_file` 재사용 및 `usage.jsonl`/리포트 감사 |

## Project Structure

```text
src/nim_worker/
├── client.py                # Track reasoning_fallback on ChatResult
├── core.py                  # Add context_files, max_tokens, reasoning_effort<->enable_thinking mapping to run_tdd_green
└── mcp_server.py            # Expose context_files, max_tokens on nim_tdd_green

.agents/skills/nim-worker/scripts/
└── nim_worker.py            # Expose --context-file, --max-tokens on tdd-green

specs/004-deep-model-eval/
├── plan.md, research.md, data-model.md, quickstart.md, contracts/deep-eval-contract.md, tasks.md
└── deep-eval-report.md      # Generated after approval-gated Stage 1 + Stage 2

/Users/dev/DEV/nim-pilot-app/case-04-deep-eval/
├── screening/<model-slug>/
└── deep/<model-slug>/
```

## Complexity Tracking

> No Constitution Check violations; table intentionally empty.
