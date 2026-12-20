# Data Model: 문서·교안·보안 경계 검증 구조

**Feature**: `010-board-ab-and-privacy-reality` | **Date**: 2026-12-20

이 기능은 런타임 DB 없이 저장소 마크다운 문서와 오프라인 검증 테스트(`pytest`)로 표현되는 **문서 도메인 모델**을 따른다.

## Entities

### 1. `BenchmarkCase` (벤치마크 비교 사례)
- `case_id`: `case-06-batch-ab` | `case-07-board-ab`
- `task_shape`: `independent_batch` (독립 3모듈 + 분리 테스트) | `interdependent_webapp` (강결합 5파일 + 단일 공유 테스트)
- `model`: 예) `gemini-helium-medium`
- `arm_a_solo` / `arm_b_worker`:
  - `pytest_summary`: 통과 수 및 실행 시간
  - `generated_lines`: 파일별 및 총 줄 수
  - `wall_seconds` / `inner_duration_seconds`
  - `tokens`: `input_tokens`, `cache_read_tokens`, `output_tokens`, `thinking_tokens`, `total_tokens`
  - `weighted_cost`: `formula_a(1/0.2/4)`, `formula_b(1/0.1/5)`, plus reference `gemini4_2026_12(1/0.05/5)` (`Arm A=70,385.0`, `Arm B=79,564.5`, `+13.04%`, noting Gemini 4 `1.25×` cache-write surcharge effective `2027-01-12`)
- `limitations`: `n=1` 단일 실행, 공급사 정액제 차감 산식 비공개, 외부 워커 지연/비용 별도, 단일 워커 모델 특성 및 강결합 구조에서의 `nim_ask` 선택 편향(`nim_tdd_batch` 미사용)

### 2. `PrivacyBoundaryMatrix` (코드 비노출 보안 경계 매트릭스)
- `user_expectation`: “로컬 LLM 워커를 쓰면 프론티어 모델은 코드를 절대 못 본다”
- `actual_guarantee`: `false` (현 구조는 OS/권한 격리가 아니라 **프롬프트·컨텍스트 규율 계층**)
- `exposure_vectors`:
  1. 동일 `repo_root` 파일 읽기 권한 보유 (`read_file`, `run_command`)
  2. `Zero Re-Read` 규칙의 비강제성 (실패·통합·디버깅·임의 판단 시 열람 가능)
  3. TDD 전제상 테스트 코드·`task_spec`·공개 심볼 계약의 프론티어 작성/열람
  4. 클라우드 프롬프트/KV 캐시 잔존 위험 (OWASP Agentic 2026 `ASI03`/`ASI06`: 최소 5분 이상 체류 및 캐시 오염 지속 가능성)
- `value_reassessment`: 목적별 판정 (`성립` / `부분 성립` / `불성립`)
- `alternatives`: 완전 로컬 단독 에이전트, 실행·추론 평면 모두 공인 egress를 차단한 에어갭/VPC 분리(마이크로VM 샌드박스 + MCP Gateway + DLP), 엔터프라이즈 ZDR/VPC 모델

### 3. `DelegationChecklist` (교안 위임 판정 체크리스트)
- `coupling`: 독립 파일/분리 테스트 vs 강결합 공유 테스트
- `scale`: 단일 150줄+ 또는 배치 2~4개 vs 소형/중소형 통합 앱
- `ttl_budget`: 예상 실행 시간 `<= 180s` (5분 캐시 TTL 안전 마진) vs `> 300s` 위험
- `sensitivity`: 일반/교육용 vs 엄격한 비노출 요구(대안 전환)
- `decision`: `Frontier Solo` | `nim_tdd_batch` | `Air-gapped / Local-only Agent`
- `escalation`: `nim_tdd_batch` 실패·`HTTP 413/429`·`180s` 타임아웃 시 무한 재시도 대신 프론티어 단독 전환 또는 태스크 분할

## Relationships

- `docs/BOARD_AB_AND_PRIVACY_REALITY.md`는 `BenchmarkCase` 2건과 `PrivacyBoundaryMatrix` 1건의 **단일 정본(SSOT)**.
- `README.md`, `docs/FINAL_PROJECT_REPORT.md`, `specs/007-worker-token-efficiency/efficiency-benchmark-report.md`는 정본의 요약과 상대 링크를 참조.
- `docs/CLASSROOM_LAB_GUIDE.md`는 `DelegationChecklist` + 정본 사례 연구 요약을 교육 흐름에 통합.
