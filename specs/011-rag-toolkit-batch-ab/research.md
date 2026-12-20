# Phase 0 Research: 독립 4-모듈 RAG 툴킷 A/B 비교 실험

**Feature**: `011-rag-toolkit-batch-ab` | **Date**: 2026-12-20

## Research Findings & Decisions

### 1. 공정한 대조군 설계 원칙
- **Decision**: 4개 순수 파이썬 표준 라이브러리 모듈(`chunker.py`, `bm25_index.py`, `log_sanitizer.py`, `eval_metrics.py`)을 상호 import 0건, 개별 동결 테스트 4개(`tests/test_*.py`), 모듈당 목표 150~210줄(합계 600~850줄)로 설계한다.
- **Rationale**: `case-07-board-ab`(강결합 5파일 + 단일 공유 테스트, `nim_ask` 4회 순차 → `+13.04% ~ +24.10%` 역전)와 대조되는 **합리적 워커 적합 조건**을 구성해 과학적 비교(`2×2` 매트릭스)를 완성한다.
- **Alternatives considered**:
  - 3개 소형 모듈 재사용: `case-06-batch-ab`와 중복되며 핸드오프 고정비 대비 출력 절감 폭이 상대적으로 작음.
  - 외부 패키지 의존(NumPy/FAISS 등): 20명 훈련생 재현성과 오프라인 격리 속도가 저하됨.

### 2. 3-Arm 비교 구조 (`arm_a_solo` vs `arm_b_nim` vs `arm_b_groq`)
- **Decision**: 동일 프론티어 모델(`gemini-helium-medium`)로 3개 Arm을 임시 격리 작업 공간에 복제해 실행한다.
  - `arm_a_solo`: MCP 워커 호출 없이 프론티어 단독으로 4개 모듈 구현.
  - `arm_b_nim`: `nim_tdd_batch` 1회 호출(`profile="nim"`, `qwen/qwen4-35b-a3b`, `batch_timeout_seconds=180.0`) + 무재읽기(`<=1KB` `quality_gate` 요약 수용).
  - `arm_b_groq`: `nim_tdd_batch` 1회 호출(`profile="groq"`, `qwen/qwen3.8-27b`, `max_tokens_cap=2048`, `min_interval_seconds=8.0`, `batch_timeout_seconds=180.0`) + 무재읽기. Groq 무료 티어(2026 기준 조직 단위 **`10 RPM / 8,000 TPM / 100 RPD / 200,000 TPD`**)에서 4개 모듈 합계가 한도 경계에 걸릴 수 있으므로, 실제 `180s` 타임아웃 또는 `HTTP 413/429` 발생 시에만 `split_2x2`(절반 배치 간 짧은 쿨다운 허용·기록)로 재실행하고 사실대로 보고.
- **Rationale**: 현재 원격 작업 환경에서 LAN `team_gpu`는 연결 불가하나 `nim`과 `groq` API 키는 모두 유효함.

### 3. Groq 자격증명 전달 주의사항
- **Decision**: `arm_b_groq` 실행 시 `GROQ_API_KEY`는 `~/.config/nim-worker/groq_api_key`(`0600`)에서 읽어 **`agy` CLI 프로세스 환경변수**로만 주입한다(Git·`config.json`·로그·프롬프트 노출 금지).
- **Rationale**: 헌법 원칙 V(API 키·비밀 보호) 및 `CLASSROOM_LAB_GUIDE.md`에 문서화된 환경변수 상속 규약 준수.

### 4. 결과 지표 및 2026-12 캐싱 기준
- **Decision**: 3가지 가중 과금 지표(`1×/0.2×/4×`, `1×/0.1×/5×`, Gemini 4 공식 암묵적 캐싱 참고 `1×/0.05×/5×`)와 5분 캐시 TTL 안전 마진(`<=180s` 준수 여부, `>300s` 초과 여부)을 함께 기록한다.
- **Rationale**: `010-board-ab-and-privacy-reality` 정본 문서(`docs/BOARD_AB_AND_PRIVACY_REALITY.md`)와 동일한 비교 기준을 유지해야 정확한 교차 대조가 가능하다.
