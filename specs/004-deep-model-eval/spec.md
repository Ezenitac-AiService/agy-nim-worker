# Feature Specification: 다중 모델 1차 스크리닝(Top 5 선정) 및 긴 코드·대용량 컨텍스트 심층 평가 (`004-deep-model-eval`)

**Feature Branch**: `004-deep-model-eval`
**Created**: 2026-12-18
**Status**: Draft
**Input**: User description: "테스트에 긴 코드를 작성하는 케이스와, 컨텍스트가 커졌을때를 추가하고, 후보 모델 하나가 탈락되었으니, 기본 성능 테스트로 모델들을 천천히 하나씩 테스트해서, 후보를 5개 추리고 후보 5개에 대한 심층 분석을 진행하는 스펙"

## Clarifications

### Session 2026-12-18

- Q: 심층 테스트(Stage 2) 대상 모델 구성 시 기존 선정 모델(`qwen/qwen4-35b-a3b`, `z-ai/glm-5.3-flash`)도 포함할까요? → A: 포함 (기존 선정 모델 `qwen/qwen4-35b-a3b`, `z-ai/glm-5.3-flash`를 기준 앵커로 반드시 포함하고, 1차 스크리닝에서 신규 유망 후보를 추가해 총 5개(또는 Top 5 + 기존 선정 모델)로 심층 평가 진행)
- Q: 대용량 컨텍스트(Large-Context) 테스트 케이스 실행 시 현재 `nim_tdd_green`에 `context_files` 인자가 없는 문제를 어떻게 처리할까요? (FR-004) → A: `nim_tdd_green`(MCP·Skill·`core.py`)에 선택적 `context_files: list[str] | None = None` 인자 추가 (기존 호환성 유지 + 민감 파일/경로 탈출 검사 동일 적용)
- Q: Stage 1(1차 기본 성능 스크리닝)에서 각 후보 모델을 몇 회 시도(`pass@1` 1회 vs `tdd-green` 최대 3회)로 평가할까요? (FR-002) → A: Option B (모델 성능뿐 아니라 서버 상태·지연 변수를 고려해 Stage 1에서도 모델당 최대 3회 `tdd-green` 루프 + `>= 2.5초` 간격으로 순차 평가)
- Q: 긴 코드 작성 케이스(~120줄 이상 모듈) 실행 시 `nim-worker`의 `max_tokens` 설정을 어떻게 적용할까요? (FR-004) → A: 기본 `4096` 유지 + 선택적 `max_tokens` 인자 지원 (기본 `4096`으로 먼저 평가하고 절단/빈 응답 발생 시 `8192` 재시도 결과도 함께 기록)
- Q: 모델 품질·성능 테스트에 추론(reasoning) 모드와 비추론(non-reasoning) 모드 비교 기준도 포함할까요? → A: 포함 (Top 5 심층 평가 시 추론/비추론 지원 여부와 모드별 지연·토큰·코드 품질 차이를 기록해 추론형/비추론형 적합도를 판정)
- Q: 추론(reasoning) 모드와 비추론(non-reasoning) 모드 비교 테스트 시 `enable_thinking` 파라미터를 어떻게 제어할까요? (FR-006) → A: `core.py`에서 `reasoning_effort="none"`일 때 `enable_thinking=False`, `"low"|"medium"|"high"`일 때 `enable_thinking=True`로 자동 매핑하고 HTTP 400 거부 시 기존 폴백 후 `unsupported_fallback`으로 기록

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 1차 기본 성능 스크리닝으로 Top 5 후보 모델 선정 (Priority: P1)

사용자는 탈락한 모델(`nvidia/nemotron-3-ultra-550b-a55b`)을 제외한 `GET /v1/models` 내 채팅/코딩 가능 후보 모델들을 40 RPM 한도를 넘기지 않도록 천천히 순차(1개씩, 안전 간격 준수) 기본 성능 테스트로 점검해 상위 **5개 후보 모델**을 추린다.

**Why this priority**: 30여 개 전체 모델에 비용·시간이 큰 긴 코드/대용량 컨텍스트 심층 테스트를 바로 돌리면 429 한도와 시간이 폭증하므로, 가벼운 1차 스크리닝으로 유망한 Top 5만 먼저 선별해야 한다.

**Independent Test**: 승인된 1차 스크리닝 실행 시 비채팅 모델(임베딩·리랭크·탐지기·PII 등)과 기존 탈락 모델을 제외한 후보들을 1개씩 순차 테스트하고, `pass@1`·지연 시간·정적 품질 점수·오류 여부를 기준으로 Top 5 후보 목록을 산출한다.

**Acceptance Scenarios**:

1. **Given** `GET /v1/models`에서 조회된 모델 목록과 탈락 모델 제외 규칙이 주어졌을 때, **When** 1차 기본 성능 스크리닝을 순차 실행하면, **Then** 각 후보 모델에 대해 1개씩 기본 TDD 태스크를 수행해 HTTP 429 폭주 없이 통과 여부·지연 시간·토큰·품질을 기록한다.
2. **Given** 1차 스크리닝 결과가 수집되었을 때, **When** 선정 기준(통과 여부 > 정적 품질 점수 > 응답 속도)을 적용하면, **Then** 심층 분석 대상 **후보 5개 모델**이 결정된다.

---

### User Story 2 - 긴 코드 생성(Long-Code) 및 대용량 컨텍스트(Large-Context) 테스트 케이스 검증 (Priority: P1)

검증자는 기존 단순·중급 태스크만으로는 드러나지 않는 추론 모델의 출력 토큰 고갈(`max_tokens` 절단/빈 `content`), 긴 모듈 내 구조 유지력, 그리고 다수의 큰 `context_files`가 주어졌을 때 기존 인터페이스·타입·규칙을 잊지 않고 반영하는 능력을 측정하는 **긴 코드 작성 케이스**와 **대용량 컨텍스트 케이스**를 구축해 Top 5 후보 모델에 적용한다.

**Why this priority**: 실제 프로젝트에서는 100~200줄 이상 모듈 구현과 수천 토큰 이상의 선행 컨텍스트 파일 참조가 빈번하므로, 이 두 조건에서의 안정성이 실전 주력 모델 선정의 핵심이다.

**Independent Test**: 오프라인 모의 검증으로 테스트 스위트 자체의 Red 상태와 품질 판정 동작을 확인한 뒤, 승인 후 Top 5 후보 모델에 긴 코드 태스크(다중 클래스/메서드 모듈 ~120줄+ 규모)와 대용량 컨텍스트 태스크(다수 참조 파일 입력)를 실행해 절단 여부·`pass@1`/`pass@3`·지연·토큰을 측정한다.

**Acceptance Scenarios**:

1. **Given** 긴 코드 생성 테스트 케이스(다중 메서드·예외 처리·상태 전이 포함, 높은 출력 토큰 요구)가 주어졌을 때, **When** Top 5 모델로 `tdd-green`을 실행하면, **Then** `max_tokens` 절단이나 빈 `content` 없이 완전한 모듈이 생성되고 테스트 통과 여부·라인 수·정적 품질 점수가 기록된다.
2. **Given** 대용량 컨텍스트 테스트 케이스(복수의 기존 도메인 모델·설정·규칙 파일이 `context_files` 또는 테스트/명세 컨텍스트로 주입됨)가 주어졌을 때, **When** Top 5 모델로 구현을 실행하면, **Then** 컨텍스트 내 기존 시그니처와 제약을 준수한 코드가 생성되며 프롬프트 토큰 수·지연 증가율·품질이 기록된다.

---

### User Story 3 - Top 5 후보 모델 심층 분석 리포트 및 최종 역할 매트릭스 (Priority: P2)

사용자는 Top 5 후보 모델의 기본·긴 코드·대용량 컨텍스트·정적 AST 품질(`audit_quality.py`)·블라인드 `git diff` 리뷰 결과를 종합한 심층 분석 리포트를 제공받아, **주력(Primary)·보조(Secondary)·긴 컨텍스트 특화·탈락(Excluded)** 역할을 확정한다.

**Why this priority**: 단순 평균 점수가 아니라 작업 유형(일반 TDD vs 긴 코드 vs 대용량 컨텍스트)별 모델 강점·한계와 비용/지연 트레이드오프를 근거로 운영 전략을 세우기 위함이다.

**Independent Test**: Top 5 전체 측정 데이터와 `usage.jsonl` 감사 결과를 바탕으로 심층 분석 리포트(`specs/004-deep-model-eval/deep-eval-report.md`)가 생성되고 시크릿 노출 0건이 확인된다.

**Acceptance Scenarios**:

1. **Given** Top 5 모델의 전 항목(기본·긴 코드·대용량 컨텍스트) 실측이 완료되었을 때, **When** 심층 분석 리포트를 생성하면, **Then** 모델별 `pass@1`/`pass@3`, 지연 백분위/평균, 토큰 효율, 빈 `content`/절단/429 발생률, 코드 품질 등급, 최종 역할 배치가 정리된다.

---

### Edge Cases

- `GET /v1/models` 내 일부 모델이 OpenAI `/chat/completions`를 지원하지 않거나(임베딩/비전 전용 등) HTTP 400/404/500을 반환할 때: 1차 스크리닝이 중단되지 않고 해당 모델을 `unsupported/error`로 기록한 뒤 다음 모델로 안전하게 진행한다.
- 1차 스크리닝 중 HTTP 429(레이트 리밋)가 발생하면 `Retry-After`를 존중하고 기본 `2.0초`보다 더 여유 있는 스크리닝 간격(예: `3.0초` 이상)으로 천천히 진행해 연속 429를 방지한다.
- 긴 코드 생성 중 `max_tokens` 한도 도달(`finish_reason: "length"` 또는 구문 오류)이 발생하면 이를 실패 원인으로 명확히 기록한다.
- 대용량 컨텍스트 입력 시 모델의 컨텍스트 한도를 초과하거나 응답 지연이 타임아웃(`60초`)을 넘기면 타임아웃/실패로 기록하고 다음 모델 평가를 계속한다.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 평가 케이스 산출물은 `/Users/dev/DEV/nim-pilot-app/case-04-deep-eval/` 하위에 1차 스크리닝 및 Top 5 심층 평가 모델별 독립 폴더로 구성해 추후 재확인이 가능하도록 보존해야 한다(MUST).
- **FR-002**: 1차 스크리닝은 `GET /v1/models` 응답에서 기존 탈락 모델(`nvidia/nemotron-3-ultra-550b-a55b`)과 명백한 비채팅 모델(임베딩, 리랭크, PII/탐지기 등)을 제외한 후보를 대상으로, 서버 상태·지연 변수를 고려해 40 RPM 보호를 위한 천천한 순차 실행(`min_interval_seconds >= 2.5초`) 및 모델당 최대 3회(`tdd-green`) 시도로 상위 **5개 후보**를 선정해야 하며, 심층 테스트(Stage 2) 대상에는 기존 선정 모델(`qwen/qwen4-35b-a3b`, `z-ai/glm-5.3-flash`)을 기준 앵커로 반드시 포함해야 한다(MUST).
- **FR-003**: 1차 스크리닝 중 개별 모델이 HTTP 400/404/5xx/타임아웃으로 실패하더라도 전체 스크리닝 루프를 중단하지 않고 실패 사유를 기록한 뒤 다음 후보로 진행해야 한다(MUST).
- **FR-004**: 심층 평가 테스트 세트에는 기존 기본 태스크 외에 ① **긴 코드 작성 케이스**(다중 클래스/메서드·상태 전이·예외 처리를 포함하는 ~120줄 이상 모듈 구현)와 ② **대용량 컨텍스트 케이스**(복수의 선행 도메인/인터페이스/규칙 컨텍스트 파일을 참조해야 통과하는 구현)가 반드시 포함되어야 하며, 이를 위해 `nim_tdd_green`(MCP·Skill CLI·`core.py`)에 선택적 `context_files` 인자(민감 파일·`repo_root` 검증 포함)와 선택적 `max_tokens` 인자(기본 `4096` 유지, 절단 시 `8192` 비교 재측정)를 추가해야 한다(MUST).
- **FR-005**: Top 5 후보 모델에 대한 심층 평가는 오프라인 검증 가능한 테스트 하니스(선행 Red 확인)를 거친 뒤, 사용자 승인 후 실환경 API로 실행해야 한다(MUST).
- **FR-006**: 코드 품질 평가는 기존 `scripts/audit_quality.py` 정적 AST 점수(`0..100`)와 모델명 익명화 **블라인드 `git diff` 리뷰** 하이브리드 방식을 유지하며, `core.py`에서 `reasoning_effort` ↔ `enable_thinking` 매핑(`"none"` -> `False`, `"low"|"medium"|"high"` -> `True`, 400 거부 시 자동 폴백)을 통해 각 모델의 **추론(reasoning) 모드 vs 비추론(non-reasoning) 모드** 지원 여부 및 모드별 지연·토큰·코드 품질 차이를 비교 기록해야 한다(MUST).
- **FR-007**: 최종 심층 분석 리포트(`specs/004-deep-model-eval/deep-eval-report.md`)에는 1차 스크리닝 요약, Top 5 선정 근거, 작업 유형별(기본/긴 코드/대용량 컨텍스트) `pass@1`·`pass@3`·지연·토큰·품질 비교표, 최종 역할 배치(주력/보조/긴 컨텍스트 특화/탈락), 그리고 `usage.jsonl` 시크릿 무노출 확인이 포함되어야 한다(MUST).

### Key Entities

- **ScreeningCandidate**: 1차 스크리닝 대상 모델(모델 ID, 필터링 사유, 기본 태스크 `pass@1`, `duration_ms`, `static_quality_score`, `error`, `selected_top5` 여부).
- **DeepEvalTask**: 심층 평가 태스크 정의(`task_id`, `category`: `baseline|long_code|large_context`, `context_files`, `test_file`, `target_file`, 예상 출력 규모).
- **DeepEvalResult**: Top 5 모델별 태스크 실행 결과(`model`, `reasoning_mode`: `reasoning|non-reasoning`, `task_id`, `passed`, `iterations`, `duration_ms`, `prompt_tokens`, `completion_tokens`, `output_lines`, `truncated_or_empty`, `static_quality_score`, `blind_review_grade`).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 1차 스크리닝이 비채팅/탈락 모델을 제외한 후보들을 순차 완주하고, 명확한 기준에 따라 **Top 5 후보 모델**을 선정한다.
- **SC-002**: 긴 코드 작성 케이스와 대용량 컨텍스트 케이스의 오프라인 테스트 하니스가 먼저 구축·검증(Red)된 뒤 Top 5 모델 전원에 동일하게 적용된다.
- **SC-003**: Top 5 모델의 모든 실측 결과(성공률, `pass@1`/`pass@3`, 지연, 토큰, 출력 라인 수, 정적 품질, 블라인드 리뷰 등급)가 `deep-eval-report.md`에 누락 없이 정리된다.
- **SC-004**: 전체 스크리닝 및 심층 평가 중 API 키 문자열 노출이 0건이다.

## Assumptions

- 1차 스크리닝의 비채팅 모델 제외 규칙은 모델 ID 키워드(`embed`, `rerank`, `pii`, `detector`, `calibration`, `safety`, `guard`, `translate`, `parse`, `ocr`) 및 기탈락 모델(`nvidia/nemotron-3-ultra-550b-a55b`)을 기준으로 적용한다.
- 모든 실환경 API 호출(1차 스크리닝 및 Top 5 심층 평가)은 계획/태스크 확정 및 사용자 승인 후에만 실행한다.
