# Implementation Plan: 실전 프로젝트 기반 MCP·Skill 및 Spec Kit 워크플로우 검증·한계 감사

**Branch**: `003-live-workflow-audit` | **Date**: 2026-12-18 | **Spec**: [spec.md](./spec.md)

## Summary

형제 디렉터리 `/Users/dev/DEV/nim-pilot-app/` 하위에 3개 독립 케이스 폴더(`case-01-speckit-tdd`, `case-02-model-benchmark`, `case-03-exception-stress`)를 `scripts/init-project.sh`로 초기화해 추후 재확인 가능하게 보존하면서, ① Spec Kit + MCP/Skill 분업 완주 ② 3종 모델(`z-ai/glm-5.3-flash`, `nvidia/nemotron-3-ultra-550b-a55b`, `qwen/qwen4-35b-a3b`) 비교 벤치마크 및 정적+프론티어 하이브리드 코드 품질 판정 ③ 6가지 예외/한계 시나리오 재현 ④ 구조화된 감사 리포트(`specs/003-live-workflow-audit/audit-report.md`) 작성을 수행한다.

## Technical Context

**Language/Version**: Python `3.12.13` (`.venv/bin/python`) + `bash` (`scripts/init-project.sh`).
**Primary Dependencies**: `nim_worker` (`mcp_server.py`, `.agents/skills/nim-worker/scripts/nim_worker.py`), `pytest 9.2.0`, `git`, `specify 1.5.1`, Python `ast` stdlib (`scripts/audit_quality.py`).
**Storage**: Persistent pilot cases under `/Users/dev/DEV/nim-pilot-app/` + `specs/003-live-workflow-audit/audit-report.md` + `~/.local/state/nim-worker/usage.jsonl`.
**Testing**: Offline TDD (`tests/unit/test_audit_quality.py`) for the static quality judge first, followed by approval-gated live pilot execution.
**Target Platform**: macOS (`darwin` aarch64), `agy 1.5.32`, live `https://integrate.api.nvidia.com/v1`.
**Constraints**: Explicit user approval required before creating `/Users/dev/DEV/nim-pilot-app/` and calling live NVIDIA NIM APIs; zero secret leakage across all outputs and reports.

## Constitution Check

| Principle | Gate Requirement | Status | Verification Strategy |
|---|---|---|---|
| **I. TDD 필수** | `audit_quality.py` 구현 전 `[TEST]` Red 확인 | PASS | `tests/unit/test_audit_quality.py` 선행 작성 후 구현 |
| **II. 오프라인 모의 검증 우선** | 정적 판정기는 오프라인 테스트 완료 | PASS | `test_audit_quality.py` 오프라인 실행 |
| **IV. 비파괴·승인 원칙** | 외부 폴더 및 실 API 호출 전 승인 게이트 | PASS | `tasks.md`에 승인 체크포인트 배치 |
| **V. API 키·비밀 보호** | 시크릿 값 미노출 | PASS | `usage.jsonl` 및 `audit-report.md` 시크릿 스캔 |

## Project Structure

```text
specs/003-live-workflow-audit/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── audit-and-quality-contract.md
├── tasks.md
└── audit-report.md                      # Generated after approval-gated live audit

scripts/
└── audit_quality.py                     # Deterministic AST static quality judge

tests/unit/
└── test_audit_quality.py                # Offline unit tests for audit_quality.py

/Users/dev/DEV/nim-pilot-app/            # Created only after user approval
├── case-01-speckit-tdd/
├── case-02-model-benchmark/
└── case-03-exception-stress/
```

## Complexity Tracking

> No Constitution Check violations; table intentionally empty.
