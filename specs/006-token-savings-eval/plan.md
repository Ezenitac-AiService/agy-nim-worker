# Implementation Plan: 프론티어 단독 vs 프론티어+워커 에이전트 토큰 절감 효과 검증

**Branch**: `006-token-savings-eval` | **Date**: 2026-12-18 | **Spec**: [spec.md](./spec.md)

## Summary

오프라인 결정적 토큰 분석기(`scripts/token_audit.py`)를 TDD(`[TEST]` Red → `[IMPL]` Green)로 구축해 `case-04` 실측 산출물(소형 `LRUCache`, 긴 코드 `OrderWorkflowEngine`, 대용량 컨텍스트 `BillingService`) 기준 3개 티어 × 4가지 시나리오(1회 통과, 2회 수정, 3회 실패 에스컬레이션, `read_file` 재읽기 안티패턴)의 프론티어 Input/Output/Total 토큰·비용 가중 절감률·손익분기점을 계산한다. 이어서 사용자 승인 후 실제 `agy --print --output-format json` A/B 실측으로 교차 검증하고 [token-savings-report.md](./token-savings-report.md)를 산출한다.

## Technical Context

**Language/Version**: Python `3.12.13` (`.venv/bin/python`) + `agy 1.5.32` CLI (`--print --output-format json`).
**Primary Dependencies**: Python stdlib (`dataclasses`, `json`, `pathlib`, `argparse`), `pytest 9.2.0`.
**Testing**: Offline TDD (`tests/unit/test_token_audit.py`) + full `.venv/bin/pytest -q` regression.
**Constraints**: Explicit user approval required before running live `agy --print` A/B sessions; zero secret leakage.

## Constitution Check

| Principle | Gate Requirement | Status |
|---|---|---|
| **I. TDD 필수** | `tests/unit/test_token_audit.py` 선행 Red 확인 후 `scripts/token_audit.py` 구현 | PASS |
| **II. 오프라인 모의 검증 우선** | 오프라인 단위 테스트 100% 통과 후 실측 승인 요청 | PASS |
| **IV. 비파괴·승인 원칙** | `agy --print` A/B 실측 전 승인 게이트 | PASS |
| **V. API 키·비밀 보호** | 리포트 및 로그 시크릿 0건 검증 | PASS |

## Project Structure

```text
scripts/
└── token_audit.py                         # Deterministic A/B token & break-even analyzer
tests/unit/
└── test_token_audit.py                    # Offline TDD unit tests for token_audit.py
specs/006-token-savings-eval/
├── plan.md, research.md, data-model.md, quickstart.md, contracts/token-audit-contract.md, tasks.md
└── token-savings-report.md                # Final A/B report + routing guide
```

## Complexity Tracking

> No Constitution Check violations; table intentionally empty.
