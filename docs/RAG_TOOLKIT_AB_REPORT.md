# 독립 4-모듈 RAG 툴킷 A/B 비교 실측 보고서 (`case-08-rag-toolkit-ab`)

- **실측 일자**: 2026-12-20 ~ 2026-12-21
- **평가 단위 (`Model + Harness`)**: 동일 프론티어 모델(`gemini-helium-medium`) 기준 단독 실행 vs `nim-worker` (`Skill CLI tdd-batch` 및 `MCP nim_tdd_batch`) 조합
- **재현 픽스처**: [benchmarks/case-08-rag-toolkit-ab/](../benchmarks/case-08-rag-toolkit-ab/) (독립 4개 순수 표준 라이브러리 모듈: `chunker.py`, `bm25_index.py`, `log_sanitizer.py`, `eval_metrics.py`)
- **통합 실측 결과 JSON (정본)**: [results_summary.json](../specs/011-rag-toolkit-batch-ab/results_summary.json)
- **CLI 태스크 파일 형식**: `nim_worker.py tdd-batch --tasks-file`에는 `{"tasks": [...]}` 래핑 객체가 아니라 **베어 JSON 배열(`[...]`)** 형식(`tasks_nim.json`, `tasks_groq.json`)을 전달합니다.

---

## 1. 최종 판정: **`Go` (독립 대형 배치 + CLI 실행에서 대규모 절감 입증)**

> **`agy` MCP 클라이언트의 3분(`3m0s`) 하드 타임아웃을 피하는 `nim_worker.py tdd-batch` Skill CLI 단일 호출 경로로 재측정한 결과, 사전 `Go` 기준을 모든 가중 지표에서 크게 통과했습니다.**
> - **`arm_b_nim_cli` (`qwen/qwen4-35b-a3b`, `non-reasoning`)**: 독립 **`14 passed (0.01s)`**, **`1,117줄`**, **`164.00초` (`safe_le_180s`)**
>   - `arm_a_solo` 대비 **비캐시 입력 `-24.29%`**, **캐시 읽기 `-79.28%`**, **출력 `-77.59%`**, **사고 `-35.56%`**
>   - 가중 과금: **`1×/0.2×/4×` `-61.30%`**, **`1×/0.1×/5×` `-59.48%`**, **Gemini 4 `1×/0.05×/5×` `-57.45%`**
>   - 워커가 놓친 `eval_metrics.py` 엣지 케이스 1건(중복 제거 vs `[:k]` 슬라이싱 순서)을 프론티어가 직접 수정·재검증한 비용까지 **모두 포함된 순수 절감 수치**입니다.

---

## 2. 최종 공정 A/B 비교표 (`cli_batch`, `gemini-helium-medium`)

| 지표 | `arm_a_solo` (단독 기준선) | **`arm_b_nim_cli`** (`qwen4-35b-a3b`) | **`arm_b_team_gpu_cli`** (`gemma4` 12B LAN) | B(`nim_cli`) vs A 변화 |
|---|---:|---:|---:|---:|
| 독립 `pytest` | **14 passed (0.01s)** | **14 passed (0.01s)** | 12 passed, 2 failed (0.03s) | 동일 100% 통과 |
| `tests/` 해시·목록 불변 | **PASS** | **PASS** | **PASS** | 변조 0건 |
| 생성 코드 총 줄 수 | 932줄 (`235/249/231/217`) | **1,117줄** (`246/309/265/297`) | 646줄 (`150/202/139/155`) | +19.8% |
| 벽시계 소요 시간 | **86.10초** | **164.00초** | 370.94초 | +77.90초 (`safe_le_180s`) |
| TTL 상태 | `safe_le_180s` | **`safe_le_180s`** | `expired_gt_300s` | 5분 TTL 안전 구간 유지 |
| 비캐시 `input_tokens` | 50,599 | **38,307** | 28,575 *(2 fail)* | **`-24.29%`** |
| `cache_read_tokens` | 272,251 | **56,408** | 9,626 *(2 fail)* | **`-79.28%`** |
| `output_tokens` | 13,713 | **3,073** | 1,636 *(2 fail)* | **`-77.59%`** |
| `thinking_tokens` | 2,604 | **1,678** | 1,041 *(2 fail)* | **`-35.56%`** |
| 가중 과금 (`1× / 0.2× / 4×`) | 159,901.2 | **61,880.6** | 37,044.2 *(2 fail)* | **`-61.30%` 절감** |
| 가중 과금 (`1× / 0.1× / 5×`) | 146,389.1 | **59,312.8** | 37,717.6 *(2 fail)* | **`-59.48%` 절감** |
| Gemini 4 참고 (`1× / 0.05× / 5×`) | 132,776.55 | **56,492.4** | 37,236.3 *(2 fail)* | **`-57.45%` 절감** |
| 워커 `calls / retries / 시간` | — | `4 / 0 / 139.9s` | `4 / 0 / 359.4s` | 재시도 0회 |
| 워커 `prompt / completion` | — | `27,103 / 16,132` | `32,479 / 13,321` | `team_gpu`: 워커 생성 트래픽 0바이트 |

> **참고**: `arm_b_team_gpu_cli`는 12/14 테스트를 통과(재시도 0회)했으나 `eval_metrics.py` 1개 함수(`test_binary_and_duplicate_handling`)에서 2건 실패했고, 프론티어 후속 수정 비용이 미포함이므로 비용 절감률 계산에서 제외합니다.

---

## 3. 사전 시행착오에서 확인된 운영 제약 (`single_4` / `split_2x2` MCP)

| Arm / 모델 / 모드 | 독립 `pytest` | 벽시계 시간 | 확인된 실제 원인 |
|---|---|---:|---|
| `arm_b_nim_compliant` (`qwen4-35b-a3b`, MCP) | `chunker.py` 1/4 PASS | 202.68초 | `chunker.py` 1회차(`38.7s`) 통과 후 **`agy` MCP 클라이언트 3분(`3m0s`) 하드 타임아웃**이 `batch_timeout_seconds=240.0`보다 먼저 발동 |
| `arm_b_groq` (`qwen3.8-27b`, MCP `split_2x2`) | FAIL (`2 errors`, 609줄) | 258.76초 | Groq 무료 티어 **`OTPM Limit = 1,000`** 초과 (`HTTP 429` 16회) |
| `arm_b_groq_compliant` (`gpt-oss-20b`, MCP `split_2x2`+`65s`) | FAIL (`4 errors`, 451줄) | 472.78초 | `HTTP 200` 정상 응답, 숨겨진 추론 토큰이 **`max_tokens_cap=2048` 한도를 소진**해 코드 절단 |

- **실전 교훈**: 4개 이상의 중·대형 독립 모듈 배치는 **`agy` MCP `3m0s` 하드 타임아웃을 피하기 위해 Skill CLI(`nim_worker.py tdd-batch --batch-timeout 360`)로 1회 실행**하는 것이 훨씬 안정적이고 빠릅니다.

---

## 4. `case-06` · `case-07` · `case-08` 3사례 종합 매트릭스

| 실험 ID | 작업 구조 | 실행 경로 | 결과 / 가중 비용 변화 | 소요 시간 | 결론 |
|---|---|---|---|---:|---|
| **`case-06-batch-ab`** | 독립 3모듈 + 분리 테스트 | `nim_tdd_batch` | **PASS (`-31.68%`)** | `70.19s` vs `23.32s` | **`Go`** |
| **`case-07-board-ab`** | 강결합 웹앱 5파일 + 단일 공유 테스트 | `nim_ask` 4회 순차 | PASS, **`+13.04% ~ +24.10%` 역전** | `403.74s` vs `40.72s` | 단독 실행 유리 |
| **`case-08-rag-toolkit-ab`** | 독립 4모듈(932~1,117줄) + 분리 테스트 | **Skill CLI `tdd-batch`** (`nim`) | **PASS (`-57.45% ~ -61.30%`)** | **`164.00s`** vs `86.10s` | **`Go`** (대형 독립 배치 최강) |

> **보안 범위 참고**: 본 실험은 더미 픽스처만 사용했으며, `local`/`team_gpu` 프로필 사용 시에도 보장 범위는 **워커 생성 트래픽 0바이트** (프론티어·테스트·명세는 별도) 입니다. 상세 보안 경계는 [BOARD_AB_AND_PRIVACY_REALITY.md](./BOARD_AB_AND_PRIVACY_REALITY.md)를 참고하세요.
