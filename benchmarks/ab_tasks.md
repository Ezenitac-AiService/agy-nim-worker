# readonly-scout 6-Task A/B Evaluation Sheet

Compare **Arm A (AGY alone)** vs **Arm B (AGY + `readonly-scout`)** on the exact same 6 questions before registering v0.2 `mcp/readonly_scout_server.py` globally.

## Task Matrix (6 Tasks)

| # | Category | Task Prompt | Wall-Clock (A vs B) | AGY Turns / Tokens (A vs B) | `file:line` Accuracy | Post-Scout Re-Read Files |
|---:|---|---|---:|---:|:---:|---:|
| 1 | `explore` (unknown location) | 중형+ 레포에서 특정 예외/재시도 설정이 결정되는 위치와 호출 흐름 찾기 | TBD | TBD | TBD | TBD |
| 2 | `explore` (unknown location) | 인증/권한 검사가 수행되는 진입점과 폴백 분기 위치 찾기 | TBD | TBD | TBD | TBD |
| 3 | `log-summary` (200+ lines) | 중간에 `AssertionError`가 숨은 200줄+ 테스트 실패 로그의 최초 원인 찾기 | TBD | TBD | TBD | TBD |
| 4 | `log-summary` (200+ lines) | 반복 워닝이 다수 포함된 빌드/런타임 실패 로그 요약 | TBD | TBD | TBD | TBD |
| 5 | Negative control (simple) | 이미 파일명을 아는 단일 함수 시그니처 확인 | TBD | TBD | TBD | TBD |
| 6 | Negative control (simple) | 50줄 미만 짧은 로그의 실패 원인 확인 | TBD | TBD | TBD | TBD |

## Decision Rubric

- **Go**: Category 1 or 2 maintains accuracy while clearly lowering AGY main context turns/usage, and most `scout` runs finish within `<= 90s`.
- **Pivot**: Category 1 triggers frequent re-reads while Category 2 wins -> drop `explore` rules and keep `log-summary` only.
- **Kill**: AGY alone beats `scout` on most of the 6 tasks -> stop at v0.1 without registering v0.2 MCP globally.
