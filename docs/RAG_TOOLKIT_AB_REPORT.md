# 독립 4-모듈 RAG 툴킷 A/B 비교 실측 보고서 (`case-08-rag-toolkit-ab`)

- **실측 일자**: 2026-12-20 ~ 2026-12-21
- **평가 단위 (`Model + Harness`)**: 동일 프론티어 모델(`gemini-helium-medium`) 기준 단독 실행 vs `nim-worker` MCP `nim_tdd_batch` 조합
- **재현 픽스처**: [benchmarks/case-08-rag-toolkit-ab/](../benchmarks/case-08-rag-toolkit-ab/) (독립 4개 순수 표준 라이브러리 모듈: `chunker.py`, `bm25_index.py`, `log_sanitizer.py`, `eval_metrics.py`)

---

## 1. 공정한 최종 판정: `Inconclusive` (판정 보류)

> **주의**: 본 실험 결과로 “프론티어 단독이 워커 아키텍처보다 우수하다”고 판정할 수 없습니다.  
> 워커가 정상 작동한 단일 모듈(`chunker.py`)은 **`38.7초`, 재시도 0회**로 1회차 통과했으나, 전체 4-모듈 배치에서는 아키텍처 자체의 한계가 아닌 **아래 3가지 환경·호출 제한·설정 제약** 때문에 완주하지 못했습니다.

1. **`agy` MCP 클라이언트 하드 타임아웃 `3m0s` (`180초`)**: `arm_b_nim_compliant` (`qwen/qwen4-35b-a3b`, `non-reasoning`)는 `chunker.py`(281줄)를 **1회차(`38.7초`, 재시도 0회)** 통과했으나, `batch_timeout_seconds=240.0` 설정과 무관하게 **MCP 클라이언트의 3분 하드 타임아웃**이 먼저 발동해 배치가 중단되었습니다.
2. **Groq `qwen/qwen3.8-27b`의 실제 `OTPM = 1,000` 제한**: `8,000 TPM`뿐 아니라 **분당 출력 토큰(`OTPM`)이 `1,000`**으로 제한되어 있어, `160~230줄` 모듈 연속 배치 시 `HTTP 429`가 16회 발생했습니다.
3. **Groq `openai/gpt-oss-20b`의 `max_tokens_cap=2048` 추론 토큰 절단**: `split_2x2` + `65초` 쿨다운으로 `HTTP 200`을 모두 받았지만, 추론 모델 특성상 숨겨진 추론 토큰이 `2,048` 한도를 대부분 소진(`5,766 / 6,144 / 6,144` 완료 토큰)하며 코드가 절단되었습니다.

---

## 2. 전체 실측 결과표

| Arm / 모델 / 모드 | 독립 `pytest` | 생성 줄 수 | 벽시계 시간 | TTL 상태 | 워커 `calls / retries / 시간` | 주요 원인 |
|---|---|---:|---:|---|---|---|
| **`arm_a_solo`** (`gemini-helium-medium`) | **14 passed (0.01s)** | **932줄** | **86.10초** | `safe_le_180s` | — | 기준선 (`w_1_02_4 = 159,901.2`) |
| `arm_b_nim` (`qwen4-35b-a3b`, `single_4`) | FAIL (`4 errors`) | 4줄 | 207.38초 | `warn_181_300s` | `status` 1건 외 미기록 | `config.json` `profiles` 미등록 + 타임아웃 |
| `arm_b_nim` (`qwen4-35b-a3b`, `split_2x2`) | FAIL (`4 errors`) | 3줄 | 409.27초 | `expired_gt_300s` | `2 / 3 / 244.1s` (`0/0 tok`) | 원격 NIM 일시 타임아웃 3회 |
| **`arm_b_nim_compliant`** (`qwen4-35b-a3b`, `non-reasoning`) | FAIL (`3 errors`, **`chunker.py` 1/4 PASS**) | **284줄** (`281/1/1/1`) | 202.68초 | `warn_181_300s` | `1 / 0 / 38.7s` (`2,691/2,095`) | **`chunker.py` 1회차 통과 후 MCP 3분 타임아웃 중단** |
| `arm_b_groq` (`qwen3.8-27b`, `single_4`) | FAIL (`4 errors`) | 4줄 | 201.08초 | `warn_181_300s` | `0` *(미기록)* | `config.json` `profiles` 미등록 + 타임아웃 |
| `arm_b_groq` (`qwen3.8-27b`, `split_2x2`) | FAIL (`2 errors`) | 609줄 (`166/233/209/1`) | 258.76초 | `warn_181_300s` | `4 / 16 / 238.8s` | **`OTPM Limit = 1,000`** 미준수 (`429` 16회) |
| `arm_b_groq_compliant` (`gpt-oss-20b`, `split_2x2`+`65s`) | FAIL (`4 errors`) | 451줄 (`24/156/108/163`) | 472.78초 | `expired_gt_300s` | `3 / 7 / 354.7s` | **`HTTP 200` 정상 응답**, `max_tokens_cap=2048` 추론 절단 |

> **참고**: `arm_a_solo` 기준선 가중 지표는 `1×/0.2×/4× = 159,901.2`, `1×/0.1×/5× = 146,389.1`, Gemini 4 참고 `1×/0.05×/5× = 132,776.55`입니다. 미완료 Arm의 낮은 프론티어 토큰은 거짓 절감이므로 비용 우열 비교에 사용하지 않습니다.

---

## 3. 실전에서 바로 쓸 개선 포인트

1. **MCP `3m0s` 타임아웃 대비**: 대형 4-모듈은 **단일 `nim_tdd_batch(4)` 대신 1~2개씩 짧게 나누거나 `nim_worker.py tdd-batch` Skill CLI**로 실행해 클라이언트 3분 타임아웃을 회피.
2. **Groq 무료 티어 모델별 제약 준수**:
   - `qwen/qwen3.8-27b`: `OTPM = 1,000` 제약 → 단일 모듈 `1,000` 출력 토큰 이내 작업에만 적합.
   - `openai/gpt-oss-20b`: `max_tokens_cap=2048`이면 추론 토큰에 잘림 → 더 큰 `max_tokens_cap` 또는 비추론 모델 사용.
3. **공정한 최종 A/B 검증 방법**: 원격 무료 API의 일시 타임아웃·OTPM 제약이 없는 **로컬/팀 LAN GPU(`team_gpu`, `gemma4`, `reasoning_effort="none"`)** 또는 **태스크별 MCP 호출**로 4/4 통과 조건을 맞춘 뒤 비용·속도를 비교해야 합니다.

> **보안 범위 참고**: 본 실험은 더미 픽스처만 사용했으며, `local`/`team_gpu` 프로필 사용 시에도 보장 범위는 **워커 생성 트래픽 0바이트(프론티어·테스트·명세는 별도)**입니다. 상세 보안 경계는 [BOARD_AB_AND_PRIVACY_REALITY.md](./BOARD_AB_AND_PRIVACY_REALITY.md)를 참고하세요.
