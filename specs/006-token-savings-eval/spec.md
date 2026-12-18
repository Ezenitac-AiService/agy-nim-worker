# Feature Specification: 프론티어 단독 vs 프론티어+워커 에이전트 토큰 절감 효과 검증 (`006-token-savings-eval`)

**Feature Branch**: `006-token-savings-eval`
**Created**: 2026-12-18
**Status**: Draft
**Input**: User description: "에이전트와 워커 구조가 실제로 에이전트 단독 진행보다 에이전트 토큰 소모량이 적어지는지 검토하는 스펙 작성"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 동일 태스크 세트 기반 A/B 대조 실험 설계 및 실행 (Priority: P1)

검증자는 동일한 코딩 태스크 세트를 **Arm A(프론티어 `agy` 단독 구현)** 와 **Arm B(프론티어 `agy` + `nim-worker` 위임 구현)** 두 조건으로 실행해, 프론티어 에이전트의 입력 토큰(Input)·출력 토큰(Output)·총 토큰(Total) 소모량과 워커 위임 시 절감률(%)을 객관적으로 비교한다.

**Why this priority**: "워커 구조가 실제로 프론티어 토큰을 줄이는가"라는 핵심 가설을 추측이 아닌 동일 조건 A/B 데이터로 입증하거나 반증하기 위함이다.

**Independent Test**: 3개 난이도(소형·긴 코드·대용량 컨텍스트/반복 수정) 태스크에 대해 Arm A와 Arm B의 턴별 프론티어 토큰 소모량을 집계하고, 도구 스키마 오버헤드와 실제 절감률을 계산한다.

**Acceptance Scenarios**:

1. **Given** 동일한 사양과 실패 테스트(`[TEST]`)가 주어졌을 때, **When** Arm A(단독)와 Arm B(워커 위임)를 각각 측정하면, **Then** 두 Arm 모두 테스트를 통과하며 프론티어 Input/Output/Total 토큰, 워커 토큰, 절감률(%)이 비교표로 산출된다.
2. **Given** 소형 태스크(~20줄)와 대형/긴 컨텍스트 태스크(~200줄+ 또는 10KB+ 컨텍스트)가 함께 주어졌을 때, **When** 두 Arm을 비교하면, **Then** 도구 호출 오버헤드로 인해 워커가 불리한 구간과 유리한 구간의 **손익분기점(Break-Even Point)** 이 식별된다.

---

### User Story 2 - 턴별 컨텍스트 누적 및 실패 재시도(TDD 루프) 토큰 오버헤드 분석 (Priority: P1)

검증자는 단일 턴뿐 아니라 1~3회 테스트 실패→수정(TDD Green) 루프가 발생할 때, Arm A(프론티어가 매 턴 전체 코드+에러 로그를 컨텍스트에 누적)와 Arm B(워커 내부에서 3회 수정 후 프론티어에는 최종 `diff_stat` 요약만 반환) 간의 누적 토큰 차이를 정량 분석한다.

**Why this priority**: 멀티턴 대화에서는 이전 턴의 소스 코드와 테스트 로그가 매 턴 입력 토큰으로 재과금(Quadratic Context Growth)되므로, 실제 절감 효과의 상당 부분이 반복 수정 루프에서 발생한다.

**Independent Test**: 1회 통과, 2회 수정 통과, 3회 실패 후 프론티어 에스컬레이션(최악의 경우 — 워커 실패 후 프론티어가 직접 인수) 3가지 시나리오의 누적 프론티어 토큰을 계산·비교한다.

**Acceptance Scenarios**:

1. **Given** 2회차에 통과하는 TDD 루프가 발생할 때, **When** Arm A와 Arm B의 누적 프론티어 토큰을 비교하면, **Then** Arm B가 중간 실패 코드와 에러 로그를 프론티어 컨텍스트에서 격리함으로써 발생하는 절감량과 절감률(%)이 수치로 입증된다.
2. **Given** 워커가 3회 실패 후 프론티어로 에스컬레이션되는 최악의 시나리오일 때, **When** 누적 프론티어 토큰을 계산하면, **Then** 위임 실패 시 발생하는 순 오버헤드(손실 토큰)가 명확히 보고된다.

---

### User Story 3 - 의사결정 가이드 및 토큰 절감 검증 리포트 산출 (Priority: P2)

사용자는 측정 결과를 바탕으로 "어떤 작업에서 워커를 쓰는 것이 프론티어 토큰을 실제로 절감하고, 어떤 작업에서는 프론티어 단독이 더 유리한지"에 대한 실무 라우팅 기준표와 검증 리포트(`specs/006-token-savings-eval/token-savings-report.md`)를 제공받는다.

**Why this priority**: 무조건 모든 작업에 워커를 쓰지 않고, 토큰 절감이 실제로 발생하는 작업에만 선택적으로 위임할 수 있는 근거 기준이 필요하다.

**Independent Test**: 검증 리포트에 태스크 유형별 A/B 수치, MCP 도구 스키마 고정 오버헤드 분석, 손익분기점, 실패 에스컬레이션 손익, 권장 라우팅 기준이 누락 없이 포함되는지 확인한다.

**Acceptance Scenarios**:

1. **Given** 모든 A/B 측정 및 시뮬레이션이 완료되었을 때, **When** `token-savings-report.md`를 생성하면, **Then** 정량 비교표, 손익분기점, 한계점(도구 정의 오버헤드·실패 에스컬레이션 비용), 그리고 실무 라우팅 가이드가 포함된다.

---

### Edge Cases

- **도구 스키마 고정 오버헤드**: MCP 서버(`nim_status`, `nim_ask`, `nim_tdd_green`) 도구 정의 자체도 매 프론티어 턴의 시스템 컨텍스트 토큰을 소모하므로, 이를 무시하면 소형 태스크의 절감 효과가 과대평가된다.
- **프론티어의 생성 파일 재읽기**: Arm B에서 프론티어가 `diff_stat`만 보지 않고 습관적으로 생성된 파일 전체를 `read_file`로 다시 읽으면 입력 토큰 절감 효과가 상쇄된다.
- **워커 3회 실패 후 에스컬레이션**: 워커가 실패해 프론티어가 `last_error_tail` + 생성된 파일을 읽고 직접 수정하게 되면 Arm A보다 오히려 프론티어 토큰이 증가할 수 있다.
- **프롬프트 캐싱(Prompt Caching) 영향**: 프론티어 모델의 캐시 히트(cached input tokens)와 비캐시 출력 토큰(output tokens, 통상 입력 대비 3–5배 단가)의 비용 가중치 차이를 구분해 해석해야 한다.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 검증 프레임워크는 동일한 태스크 3개 티어(① 소형 ~20줄, ② 긴 코드 ~150–300줄, ③ 대용량 컨텍스트 10KB+ / 멀티턴 수정 루프)에 대해 Arm A(프론티어 단독)와 Arm B(프론티어 + `nim-worker`)의 프론티어 토큰 소모량을 비교해야 한다(MUST).
- **FR-002**: 프론티어 토큰 측정 방식은 ① 실제 `agy --print --output-format json`(승인 후 실행) A/B 실측과 ② `case-04` 실측 생성 산출물 기반 오프라인 결정적 토큰 분석기(`scripts/token_audit.py`)를 병행해 교차 검증해야 한다(MUST).
- **FR-003**: 분석기는 단순 총 토큰뿐 아니라 **프론티어 Input 토큰**, **프론티어 Output 토큰**(고단가), **MCP 도구 스키마 고정 오버헤드**, **워커 토큰**, **프론티어 토큰 절감률(%)** 을 분리 집계해야 한다(MUST).
- **FR-004**: 분석기는 정상 1회 통과, 2회차 자가 수정 통과, 3회 실패 후 프론티어 에스컬레이션, 그리고 프론티어가 결과 파일을 `read_file`로 재읽기하는 안티패턴까지 4가지 시나리오의 손익을 모두 계산해야 한다(MUST).
- **FR-005**: 오프라인 토큰 분석기 스크립트(`scripts/token_audit.py`)는 TDD(`[TEST]` Red → `[IMPL]` Green)로 검증되어야 하며, 실제 API 키나 외부 네트워크 없이 단위 테스트가 100% 통과해야 한다(MUST).
- **FR-006**: 최종 검증 리포트(`specs/006-token-savings-eval/token-savings-report.md`)에 A/B 비교표, 손익분기점(Break-Even), 출력 토큰 절감 효과, 실패 에스컬레이션 리스크, 실무 라우팅 기준을 정리하고 시크릿 노출 0건을 확인해야 한다(MUST).

### Key Entities

- **BenchmarkTaskTier**: A/B 비교 대상 태스크(`tier`: `small|long_code|large_context`, 사양 크기, 컨텍스트 크기, 테스트 크기, 생성 코드 크기).
- **ArmTokenMetrics**: 단일 Arm(`frontier_only` | `frontier_plus_worker`)의 턴별/누적 토큰 지표(`frontier_input_tokens`, `frontier_output_tokens`, `frontier_total_tokens`, `schema_overhead_tokens`, `worker_total_tokens`, `turns`).
- **SavingsComparison**: Arm A 대비 Arm B의 절감 결과(`input_savings_pct`, `output_savings_pct`, `total_savings_pct`, `break_even_reached`, `verdict`).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 3개 티어(소형·긴 코드·대용량 컨텍스트) 및 4가지 루프/에스컬레이션 시나리오에 대해 Arm A vs Arm B의 프론티어 Input/Output/Total 토큰 및 절감률(%)이 재현 가능하게 산출된다.
- **SC-002**: MCP 도구 스키마 오버헤드와 프론티어 파일 재읽기 안티패턴의 영향이 정량적으로 분리되어 보고된다.
- **SC-003**: `scripts/token_audit.py` 단위 테스트를 포함한 전체 오프라인 `.venv/bin/pytest -q`가 100% 통과한다.
- **SC-004**: 검증 리포트 및 로그에서 API 키 노출이 0건이다.

## Assumptions

- `case-04-deep-eval`에서 이미 실측 생성된 실제 코드(`task_lru.py`, `order_engine.py`, `billing_service.py` 및 `ctx_01..04`)를 A/B 비교의 실제 데이터 소스로 재활용할 수 있다.
- 실제 `agy --print` CLI 호출이나 외부 NIM API 호출이 포함될 경우 사용자 승인 게이트를 거쳐 실행한다.
