# 다중 모델 1차 스크리닝 & Top 5 심층 분석 리포트 (`004-deep-model-eval`)

**Date**: 2026-12-18 | **Artifacts**: `/Users/dev/DEV/nim-pilot-app/case-04-deep-eval/` | **Endpoint**: `https://integrate.api.nvidia.com/v1`

---

## 1. Stage 1 순차 스크리닝 요약 (`GET /v1/models` 33종)

- **제외 처리**: 기탈락 1종(`nvidia/nemotron-3-ultra-550b-a55b`) + 비채팅 키워드 14종(`embed`, `pii`, `detector`, `calibration`, `guard`, `nvclip`, `translate` 등)
- **실행 결과 (18종 순차 테스트, `min_interval=2.5s`, `timeout=30s`)**:
  - **1회 통과(`pass@1`) 8종**: `nvidia/nemotron-3.5-bolt-e4b` (`2.5s`, q=80), `poolside/laguna-xs-2.1` (`3.6s`, q=80), `qwen/qwen4-35b-a3b` (`4.9s`, q=100), `thinkingmachines/inkling-2-mini` (`5.8s`, q=80), `nvidia/nemotron-3.5-super-vl-120b-a12b` (`8.6s`, q=80), `nvidia/nemotron-3.5-lightning-30b-a3b` (`13.4s`, q=80), `z-ai/glm-5.3-flash` (`18.5s`, q=100), `minimaxai/minimax-m3.1-flash` (`57.2s`, q=80)
  - **2회 통과 2종**: `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning` (`15.5s`, q=100), `moonshotai/kimi-k3.1-pro` (`118.7s`, q=80)
  - **HTTP 404 미제공 6종**: `starcoder2-15b`, `gemma-3-12b-it`, `gemma-3-4b-it`, `cosmos-reason2-8b`, `nemotron-3.5-decision-8b`, `pplx-decider-v1.3`
  - **타임아웃 실패 2종**: `stepfun-ai/step-5-preview` (`124s`), `thinkingmachines/inkling-2-small` (`125s`)
- **선정된 Stage 2 Top 5** (기존 앵커 2종 + 신규 최상위 3종):
  1. `qwen/qwen4-35b-a3b` (기존 앵커)
  2. `z-ai/glm-5.3-flash` (기존 앵커)
  3. `nvidia/nemotron-3.5-bolt-e4b`
  4. `poolside/laguna-xs-2.1`
  5. `thinkingmachines/inkling-2-mini`

---

## 2. Stage 2 Top 5 심층 평가 매트릭스 (기본 · 긴 코드 · 대용량 컨텍스트 · 추론 vs 비추론)

| Model | Mode | Task (`max_tokens`) | Passed | Iter | `duration_ms` | Prompt Tok | Comp Tok | Lines | Static Q | Blind Grade |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `qwen/qwen4-35b-a3b` | `reasoning` | `baseline_lru` (4096) | True | 1 | 4,241 | 310 | 448 | 44 | 60 | A- (`OrderedDict` O(1)) |
| `qwen/qwen4-35b-a3b` | `reasoning` | `long_order_engine` (4096) | True | 1 | 25,809 | 565 | 3,312 | 394 | **100** | **A** (`Enum`+`dataclass`) |
| `qwen/qwen4-35b-a3b` | `reasoning` | `large_ctx_billing` (4096) | True | 1 | 4,276 | 1,987 | 565 | 49 | **100** | **A** (중간 규칙 정확 반영) |
| `qwen/qwen4-35b-a3b` | `non-reasoning` | `baseline_lru` (4096) | True | 1 | **1,748** | 311 | 185 | 22 | 80 | **A** (`OrderedDict` O(1)) |
| `qwen/qwen4-35b-a3b` | `non-reasoning` | `long_order_engine` (4096) | True | 1 | 18,494 | 566 | 2,116 | 277 | **100** | **A** (`Enum`+`dataclass`) |
| `qwen/qwen4-35b-a3b` | `non-reasoning` | `large_ctx_billing` (4096) | True | 1 | **1,593** | 1,988 | 159 | 17 | 80 | **A** (중간 규칙 정확 반영) |
| `thinkingmachines/inkling-2-mini` | `reasoning` | `baseline_lru` (4096) | True | 1 | 4,667 | 356 | 709 | 22 | 80 | A- (`OrderedDict` O(1)) |
| `thinkingmachines/inkling-2-mini` | `reasoning` | `long_order_engine` (4096) | True | 2 | 18,174 | 3,415 | 6,569 | 198 | **100** | B+ (2회차 자가수정) |
| `thinkingmachines/inkling-2-mini` | `reasoning` | `large_ctx_billing` (4096) | True | 1 | 8,286 | 2,346 | 1,787 | 14 | 80 | A- |
| `thinkingmachines/inkling-2-mini` | `non-reasoning` | `baseline_lru` (4096) | True | 1 | **1,370** | 354 | 405 | 24 | 80 | **A** (`OrderedDict` O(1)) |
| `thinkingmachines/inkling-2-mini` | `non-reasoning` | `long_order_engine` (4096) | True | 1 | **9,529** | 676 | 4,080 | 194 | **100** | **A** (최속 1회 통과) |
| `thinkingmachines/inkling-2-mini` | `non-reasoning` | `large_ctx_billing` (4096) | True | 1 | 5,146 | 2,344 | 1,303 | 11 | 80 | A- |
| `z-ai/glm-5.3-flash` | `reasoning` | `baseline_lru` (4096) | True | 1 | 5,643 | 283 | **172** | 22 | 80 | **A** (`OrderedDict` O(1)) |
| `z-ai/glm-5.3-flash` | `reasoning` | `long_order_engine` (4096) | True | 1 | **12,674** | 517 | **1,334** | 164 | **100** | **A** (토큰 효율 최강) |
| `z-ai/glm-5.3-flash` | `reasoning` | `large_ctx_billing` (4096) | True | 1 | 4,084 | 1,911 | **218** | 23 | **100** | **A** |
| `z-ai/glm-5.3-flash` | `non-reasoning` | `baseline_lru` (4096) | True | 1 | 9,445 | 283 | 496 | 22 | 80 | B+ |
| `z-ai/glm-5.3-flash` | `non-reasoning` | `long_order_engine` (4096) | **False** | 3 | 152,563 | 2,113 | 12,288 | **0** | 80 | **F** (빈 `content` 고갈) |
| `z-ai/glm-5.3-flash` | `non-reasoning` | `long_order_engine` (**8192**) | True | 1 | 177,828 | 517 | 4,557 | 326 | 100 | B (극심한 지연) |
| `z-ai/glm-5.3-flash` | `non-reasoning` | `large_ctx_billing` (4096) | True | 1 | 14,619 | 1,911 | 1,383 | 29 | 100 | B+ |
| `nvidia/nemotron-3.5-bolt-e4b` | `reasoning` | `baseline_lru` / `long` / `ctx` | True (3/3) | 1/2/1 | 21.0s / 68.7s / 13.4s | 327 / 3,466 / 1,931 | 1,496 / 6,254 / 1,284 | 63/165/30 | 80/80/100 | B- (긴 코드 2회차) |
| `nvidia/nemotron-3.5-bolt-e4b` | `non-reasoning` | `baseline_lru` / `long` / `ctx` | True (3/3) | 1/2/1 | 4.3s / 35.4s / 3.6s | 325 / 3,334 / 1,929 | 261 / 3,310 / 288 | 30/144/20 | 80/80/80 | B (긴 코드 2회차) |
| `poolside/laguna-xs-2.1` | `reasoning` | `baseline_lru` / `long(4096,8192)` / `ctx` | **False** on long | 1/3/3/1 | 5.5s / 76.5s / 80.5s / 11.3s | — | — | 22/290/270/14 | 80/0/0/80 | **F** (긴 코드 불가) |
| `poolside/laguna-xs-2.1` | `non-reasoning` | `baseline_lru` / `long(4096,8192)` / `ctx` | **False** on long | 1/3/3/1 | 1.7s / 53.5s / 49.2s / 1.9s | — | — | 23/285/244/15 | 80/100/100/80 | **F** (긴 코드 불가) |

---

## 3. 최종 역할 배치 매트릭스

| 역할 | 권장 모델 | 권장 모드 | 근거 |
|---|---|---|---|
| **주력 (Primary — All-Rounder & Large-Context)** | **`qwen/qwen4-35b-a3b`** | 기본 `non-reasoning` (복합 시 `reasoning`) | 추론·비추론 **6/6 `pass@1` 100%**, 대용량 컨텍스트 `1.6초` (`159` tok), 긴 코드 277~394줄 `q=100` |
| **고속 보일러플레이트 / 긴 코드 특화 (Fast Secondary)** | **`thinkingmachines/inkling-2-mini`** | **`non-reasoning` 전용** | 비추론 `3/3 pass@1`, 긴 코드 **`9.5초`** (최속, `q=100`), LRU `1.37초` |
| **추론 모드 토큰 효율 특화 (Reasoning Secondary)** | **`z-ai/glm-5.3-flash`** | **`reasoning` 전용** | 추론 `3/3 pass@1`, 출력 토큰 최소(`172` / `1,334` / `218` tok), `q=100`. *(비추론 모드 사용 금지: `4096` 빈 응답 발생)* |
| **예비 폴백 (Fallback)** | `nvidia/nemotron-3.5-bolt-e4b` | `non-reasoning` | 6/6 통과하나 긴 코드 2회차 소요(`35.4s`) |
| **탈락 (Excluded)** | `poolside/laguna-xs-2.1`, `nvidia/nemotron-3-ultra-550b-a55b` | — | `laguna-xs-2.1`은 `8192` 토큰에서도 긴 코드 3회 실패, `nemotron-3-ultra`는 O(N) LRU 및 높은 지연 |

---

## 4. 시크릿 비노출 및 오프라인 회귀 확인

- `~/.local/state/nim-worker/usage.jsonl` 및 본 리포트에서 API 키 문자열 노출 **0건** 확인.
- 본체 저장소(`.venv/bin/pytest -q`) 전체 오프라인 회귀 스위트 통과 유지.
