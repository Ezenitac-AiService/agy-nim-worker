# 독립 4-모듈 RAG 툴킷 A/B 비교 실측 보고서 (`case-08-rag-toolkit-ab`)

- **실측 일자**: 2026-12-20
- **평가 단위 (`Model + Harness`)**: 동일 프론티어 모델(`gemini-helium-medium`) 기준 단독 실행 vs `nim-worker` MCP `nim_tdd_batch` 조합
- **재현 픽스처**: [benchmarks/case-08-rag-toolkit-ab/](../benchmarks/case-08-rag-toolkit-ab/) (독립 4개 순수 표준 라이브러리 모듈: `chunker.py`, `bm25_index.py`, `log_sanitizer.py`, `eval_metrics.py`)

---

## 1. 핵심 결론 (정직한 판정)

> **사전 기준 판정: `Kill / Blocked` (실측 실패 — 워커가 코드 작성 전 타임아웃/미설정으로 종료)**
> - **`arm_a_solo` (프론티어 단독)**: **`14 passed (0.01s)`**, **932줄** 완성, **`86.10초`** (5분 캐시 TTL 안전 구간 내).
> - **`arm_b_nim` (`single_4`)**: **`4 errors (0/4)`**, **4줄(스텁 미수정)**, **`207.38초`**.
> - **`arm_b_groq` (`single_4`)**: **`4 errors (0/4)`**, **4줄(스텁 미수정)**, **`201.08초`**.
> - **중요 주의**: `arm_b_nim`/`arm_b_groq`의 낮은 토큰 수치(`56,197.6` / `45,550.2`)는 코드를 완성해서 아낀 비용이 아니라 **실패로 아무 코드도 작성하지 못해 발생한 거짓 절감**입니다.

---

## 2. 3-Arm 실측 결과표

| 지표 | `arm_a_solo` (단독) | `arm_b_nim` (`single_4`) | `arm_b_groq` (`single_4`) |
|---|---:|---:|---:|
| 독립 `pytest -q -c /dev/null -p no:cacheprovider` | **14 passed (0.01s)** | FAIL (`4 errors in 0.06s`) | FAIL (`4 errors in 0.06s`) |
| `tests/` 해시·파일 목록 불변 | **PASS (`true`)** | PASS (`true`) | PASS (`true`) |
| 생성 코드 총 줄 수 (4파일) | **932줄** | 4줄 (스텁 그대로) | 4줄 (스텁 그대로) |
| 파일별 줄 수 (`chunker` / `bm25` / `sanitizer` / `metrics`) | `235 / 249 / 231 / 217` | `1 / 1 / 1 / 1` | `1 / 1 / 1 / 1` |
| 벽시계 소요 시간 (`wall_seconds`) | **86.10초** | 207.38초 | 201.08초 |
| `agy` 내부 실행 시간 | **81.31초** | 203.26초 | 196.13초 |
| TTL 상태 (`<=180s` / `181~300s` / `>300s`) | **`safe_le_180s`** | `warn_181_300s` | `warn_181_300s` |
| 비캐시 `input_tokens` | 50,599 | 37,173 *(미완)* | 32,533 *(미완)* |
| `cache_read_tokens` | 272,251 | 46,403 *(미완)* | 21,786 *(미완)* |
| `output_tokens` | 13,713 | 2,436 *(미완)* | 2,165 *(미완)* |
| `thinking_tokens` | 2,604 | 917 *(미완)* | 907 *(미완)* |
| 가중 과금 (`1× / 0.2× / 4×`) | **159,901.2** | *(비교 불가 — 미완)* | *(비교 불가 — 미완)* |
| 가중 과금 (`1× / 0.1× / 5×`) | **146,389.1** | *(비교 불가 — 미완)* | *(비교 불가 — 미완)* |
| Gemini 4 참고 (`1× / 0.05× / 5×`) | **132,776.55** | *(비교 불가 — 미완)* | *(비교 불가 — 미완)* |

---

## 3. 실측 실패 원인 진단 (`usage.jsonl` & 설정 확인)

1. **`usage.jsonl`에 `tdd-green` 기록이 0건**:
   - 실행 시각 동안 기록된 항목은 `status` 1건(`145ms`, `HTTP 200`)뿐이고, `tdd-green` / `tdd-batch` 완료 로그가 전혀 남지 않았습니다.
2. **호스트 `~/.config/nim-worker/config.json`에 `profiles` 블록 미등록**:
   - 현재 전역 `config.json`은 구형 단일 형식(`base_url`, `model`, `min_interval_seconds`)만 들어 있어 `profile="nim"` / `profile="groq"` 다중 프로필 구성이 반영되어 있지 않습니다.
3. **MCP 도구 호출 `~180~200s` 블로킹/타임아웃**:
   - 두 Arm 모두 `~201–207초`에 종료됐고 스텁 파일 4개가 전혀 수정되지 않았습니다.
   - 이는 **`nim_tdd_batch` 동기 실행이 실제 환경에서 안정적으로 반환되지 않으면, 프론티어 단독(`86.10초`, 932줄 완성)보다 시간만 2.3배 이상 낭비하고 결과물은 0줄**이 되는 현실적 운영 리스크를 그대로 보여 줍니다.

---

## 4. `case-07-board-ab`와의 대조 요약

| 실험 ID | 작업 구조 | 결과 | 소요 시간 | 교훈 |
|---|---|---|---|---|
| **`case-06-batch-ab`** | 독립 3모듈 + 분리 테스트 | `nim_tdd_batch` **PASS (`-31.68%`)** | `70.19s` vs `23.32s` | 설정·규모가 맞는 배치에서는 유효 |
| **`case-07-board-ab`** | 강결합 웹앱 5파일 + 단일 공유 테스트 | 양쪽 PASS, **비용 `+13.04% ~ +24.10%` 역전** | `403.74s` vs `40.72s` | 강결합 앱은 단독 실행이 유리 |
| **`case-08-rag-toolkit-ab`** | 독립 4모듈(932줄 규모) + 분리 테스트 | 단독 **PASS (`86.10s`)**, `arm_b_nim`/`groq` **FAIL (`0/4`)** | `201~207s` vs `86.10s` | `profiles` 미등록·MCP 타임아웃 시 워커 가동 실패 → 단독 실행으로 즉시 에스컬레이션 필요 |

---

## 5. 한계 및 후속 조치 제안

- **단일 실행(`n=1`)** 및 **호스트 `config.json` 미설정** 상태의 결과입니다.
- **후속 조치**:
  1. `~/.config/nim-worker/config.json`에 `nim`·`groq` `profiles` 블록을 정식 등록(승인 후)
  2. `run_benchmark.py`에서 `agy_json["response"]`를 결과 JSON에 보존해 실패 원인을 바로 관측 가능하도록 개선
  3. **Skill CLI(`nim_worker.py tdd-batch`) 직접 실행** 또는 **`split_2x2` 분할 배치**로 재측정해 `arm_b_nim` / `arm_b_groq`의 실제 통과 비용을 다시 비교

> **보안 범위 참고**: 본 실험은 더미 픽스처만 사용했으며, `local`/`team_gpu` 프로필 사용 시에도 보장 범위는 **워커 생성 트래픽 0바이트(프론티어·테스트·명세는 별도)**입니다. 상세 보안 경계는 [BOARD_AB_AND_PRIVACY_REALITY.md](./BOARD_AB_AND_PRIVACY_REALITY.md)를 참고하세요.
