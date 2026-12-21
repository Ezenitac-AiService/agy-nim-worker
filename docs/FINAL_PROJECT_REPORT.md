# `agy-nim-worker` 최종 결과 보고서

- **작성 일자**: 2026-12-21 *(최초 2026-12-18, `008`–`011` 반영 갱신)*
- **대상 저장소**: [Ezenitac-AiService/agy-nim-worker](https://github.com/Ezenitac-AiService/agy-nim-worker) (`main`)
- **적용 헌법**: [.specify/memory/constitution.md](../.specify/memory/constitution.md) (`v1.2.1`, 11대 원칙)
- **오프라인 테스트 현황**: **110 passed** (`unit` / `integration` / `contract` / `e2e`), 시크릿·로컬 경로 노출 **0건**

---

## 1. 프로젝트 배경 및 최종 달성 가치

> **핵심 미션**: **“구현 코드를 외부 클라우드로 노출하지 않는 로컬 LLM 워커 아키텍처”** 를 실무 목표로 하되, **“GTX 960 2GB 환경의 20명 훈련생 실습 제약”** 을 해결하기 위해 **단일 MCP TDD 워커 + Provider-Agnostic 설정 프로필**로 교육과 실무를 하나로 통합했습니다.

1. **20명 무하드웨어 실습 (`nim` / `groq` 프로필)**: GPU가 없는 훈련생도 NVIDIA NIM 또는 Groq 무료 티어로 동일한 SDD + TDD 오케스트레이터-워커 워크플로우를 실습
2. **워커 생성 트래픽 0바이트 실무 (`local` / `team_gpu` 프로필)**: 팀당 1대 RTX 3060 12GB LAN 서버(`gemma4:12b`)나 개인 로컬 서버로 프로필만 전환하면 **워커 생성 트래픽 0바이트** (프론티어·테스트·명세는 별도) 로 실행 *(기술적 한계 및 정직한 보안 경계는 [BOARD_AB_AND_PRIVACY_REALITY.md](./BOARD_AB_AND_PRIVACY_REALITY.md) 참고)*
3. **정직한 토큰·비용 경제학 실증**: “무조건 50% 절감” 같은 과장을 배격하고, **언제 이득이고 언제 손해인지**(재읽기·3회 실패·5분 캐시 TTL 만료)를 오프라인·실측 A/B 데이터로 증명

---

## 2. 최종 아키텍처

```mermaid
flowchart LR
    U["개발자 / 훈련생"] --> F["Frontier Orchestrator (agy)<br/>Spec · Plan · Tasks · RED 테스트 · 체크포인트 리뷰"]
    F -->|"nim_tdd_batch (1회 호출, <=180s)<br/>경로 + 명세만 전달"| M["Standalone MCP / Skill Worker<br/>(src/nim_worker)"]
    M -->|"<=1KB QualityGateSummary<br/>(diff_stat · 심볼 · 경고 · 통과수)<br/>생성 파일 read_file 금지"| F

    subgraph Gate["무결성 · 보안 게이트 (quality_gate.py / security.py)"]
        G1["SHA-256 테스트 동결 + passed>=1 & skipped==0"]
        G2["AST 보상해킹 탐지 휴리스틱 + 민감파일 차단"]
        G3["NVIDIA_API_KEY *.nvidia.com 도메인 격리 + RFC 1918 CIDR"]
    end

    M --- Gate
    M -->|"profile=nim (public_https)"| P1["NVIDIA NIM<br/>qwen/qwen4-35b-a3b"]
    M -->|"profile=groq (cap=2048, 8s)"| P2["Groq Free Tier<br/>qwen3.8-27b / gpt-oss-20b/120b"]
    M -->|"profile=team_gpu (private_lan)<br/>워커 트래픽 0바이트"| P3["팀 LAN RTX 3060 12GB<br/>Ollama gemma4 (reasoning=none)"]
```

---

## 3. 실측 검증 결과 종합

### 3.1 프론티어 단독 vs 프론티어+워커 실측 A/B (`agy 1.5.32 --output-format json`)

#### A. 단일 태스크 실측 ([token-savings-report.md](../specs/006-token-savings-eval/token-savings-report.md))

| 태스크 | Arm | `pytest` | 미캐시 입력 | 캐시 읽기 (`cache_read`) | **출력 토큰 (`output`)** | 사고 (`thinking`) | **실질 과금 지수 (`1 / 0.2 / 4`)** | 소요 시간 |
|---|---|:---:|---:|---:|---:|---:|---:|---:|
| `small` (`LRUCache`) | 단독(A) | PASS | 20,302 | 35,971 | 1,040 | 393 | 31,656.2 | 16.18s |
| `small` (`LRUCache`) | **워커(B)** | PASS | 15,988 | **17,167** (-52.3%) | **694** (-33.3%) | 509 | **22,197.4 (-29.88%)** | 18.82s |
| `long_code` (`OrderEngine`) | 단독(A) | PASS | 20,372 | 42,478 | 2,663 | 1,017 | 39,519.6 | 19.92s |
| `long_code` (`OrderEngine`) | **워커(B)** | PASS | 16,033 | **17,162** (-59.6%) | **689** (**-74.1%**) | **491** (-51.7%) | **22,221.4 (-43.77%)** | 31.53s |

#### B. 3-태스크 배치 실측 ([efficiency-benchmark-report.md](../specs/007-worker-token-efficiency/efficiency-benchmark-report.md))

동일한 3개 모듈(`task_lru.py` + `order_engine.py` + `billing_service.py` + `ctx_01..04`)을 대상으로 **프론티어 단독 배치(Arm A)** 와 **`nim_tdd_batch` 1회 호출(Arm B, 무재읽기)** 를 비교했습니다.

| 지표 | Arm A: 프론티어 단독 (배치) | Arm B: 프론티어 + `nim_tdd_batch` | 변화율 |
|---|---:|---:|---:|
| 독립 `PYTHONPATH=. pytest -q` | **3 passed (0.00s)** | **3 passed (0.01s)** | 동일 PASS |
| 생성 코드 총 줄수 | 185줄 | 318줄 | +133줄 |
| **캐시 읽기 (`cache_read_tokens`)** | 40,676 | **8,711** | **-78.58%** |
| **출력 토큰 (`output_tokens`)** | 3,953 | **673** | **-82.97%** |
| **사고 토큰 (`thinking_tokens`)** | 1,366 | **221** | **-83.82%** |
| **실질 과금 지수 (`1x / 0.2x / 4x`)** | **43,863.2** | **29,966.2** | **-31.68% 절감** |
| 소요 시간 (Wall-clock) | 23.32s | **70.19s** (`180s` 5분 TTL 안전 마진 내) | +46.87s |

> **대형 독립 배치 실측 (`case-08-rag-toolkit-ab`)**: `agy` MCP 클라이언트의 3분(`3m0s`) 하드 타임아웃을 피하는 **`nim_worker.py tdd-batch` Skill CLI** 단일 호출(`nim`, `non-reasoning`)로 독립 4개 모듈(1,117줄)을 실행한 결과, **`14 passed (0.01s)`**, **`164.00s` (`safe_le_180s`)**, 가중 비용 **`-57.45% ~ -61.30%` 절감 (`Go`)** 을 달성했습니다. 상세: [RAG_TOOLKIT_AB_REPORT.md](./RAG_TOOLKIT_AB_REPORT.md) / 정본 JSON: [results_summary.json](../specs/011-rag-toolkit-batch-ab/results_summary.json).

### 3.2 긴 맥락(100k+) 배치 및 5분 캐시 TTL 만료 역전 분석 ([token_audit.py](../scripts/token_audit.py))

| 컨텍스트 | 배치 수 | 태스크당 출력 | 5분 캐시 TTL | vs 단독(건별) | vs 단독(배치) | 손익분기 총 출력 |
|---:|---:|---:|:---:|---:|---:|---:|
| 20,000 | 5 | 600 | 유지(`<=180s`) | **+82.12%** | **+60.48%** | 450 tok |
| 120,000 | 5 | 600 | 유지(`<=180s`) | **+80.46%** | **+41.27%** | 450 tok |
| 120,000 | 3 | 850 | 유지(`<=180s`) | **+68.28%** | **+40.43%** | 360 tok |
| 120,000 | 5 | 600 | **만료(`1.25x` 재쓰기)** | +30.82% | **-107.87% (손실 역전)** | 450 tok |

- **3대 손실 안티패턴(반드시 회피)**:
  1. **5분 프롬프트 캐시 TTL 만료**: 워커가 5분(300s)을 넘기면 120k 맥락 복귀 캐시 재쓰기로 **`-107.87%` 역전** → 기본 타임아웃 `180s`·권장 배치 `2–4개` 강제
  2. **생성 파일 습관적 `read_file` 재읽기**: 소형 태스크 기준 **`-59.76%` 손실** → `<=1KB` `quality_gate` 요약만 확인
  3. **워커 3회 실패 후 프론티어 인수**: **`-45.6%` ~ `-92.9%` 순손실** → 설계·복잡 디버깅·150줄 미만 수정은 프론티어 단독 처리

### 3.3 3종 백엔드 · 5개 모델 실측 비교 (`task_lru` + `order_engine` + `billing_service` + `ctx_01..04`)

| 프로필 | 모델 / 핵심 옵션 | `network_scope` | 3-태스크 통과 (시도) | 소요 시간 | 워커 토큰 | 경고 수 | 클라우드 전송 |
|---|---|---|:---:|---:|---:|---:|:---:|
| **`nim`** | `qwen/qwen4-35b-a3b` | `public_https` | **3/3 PASS** (`1/1/1`) | 70.19s (`agy` 포함) | ~5,500 | **0** | 원격(민감 차단) |
| **`groq`** | **`qwen/qwen3.8-27b`** (`cap=2048`, `8.0s`) | `public_https` | **3/3 PASS** (`1/1/1`) | 24.97s | **4,116 (최소)** | 2 | 원격(민감 차단) |
| **`groq`** | **`openai/gpt-oss-20b`** (`cap=2048`, `8.0s`) | `public_https` | **3/3 PASS** (`1/1/1`) | **24.51s (최속)** | 5,713 | 1 | 원격(민감 차단) |
| **`groq`** | `openai/gpt-oss-120b` (`cap=2048`, `8.0s`) | `public_https` | **3/3 PASS** (`1/1/1`) | 27.21s | 6,001 | 1 | 원격(민감 차단) |
| **`team_gpu`** | **`gemma4` 12B (`reasoning_effort="none"`, RTX 3060)** | **`private_lan`** | **3/3 PASS** (`1/2/1` 자가수정) | **69.05s** | 7,262 | **0** | **워커 트래픽 0바이트 (사내 LAN)** |

- **현장 튜닝 노하우 2건**:
  - **Ollama `gemma4:12b`**: 기본 모드(`4.71s`)에서 과도한 추론 토큰을 생성하므로 **`reasoning_effort="none"`** 적용 시 **`0.47s`(10배 가속)** 되어 RTX 3060 12GB에서도 `69.05s`·경고 0건으로 3개 모듈을 완주합니다.
  - **Groq 무료 티어**: `User-Agent` 헤더(Cloudflare 1010 방지) + `max_tokens_cap=2048` + `8.0s` 간격 적용 시 `8,000 TPM` 한도 내에서 3종 모델 모두 429/413 없이 `24–27s`에 전원 1회차 통과했습니다.

---

## 4. 비판적 검토 반영 및 보안·헌법 고도화

클로드 세션 실측과 외부 비판 분석, 다중 페르소나 심층 감사를 교차 검토해 다음 사항을 코드와 [constitution.md](../.specify/memory/constitution.md) (`v1.2.1`, 원칙 IX–XI)에 영구 반영했습니다.

- **보안·SSRF 방어**: Python 3.12 `ip.is_private`의 함정(클라우드 메타데이터 `169.254.169.254` 포함)을 차단하기 위해 엄격한 **RFC 1918 CIDR + Link-Local 명시 거부** 적용
- **자격증명 도메인 격리**: `NVIDIA_API_KEY` / `~/.config/nim-worker/api_key`는 `*.nvidia.com` 외의 로컬·LAN·Groq 엔드포인트로 **절대 전송 금지**
- **테스트 무결성 게이트**: 단순 종료 코드 `0` 신뢰 금지 → `test_files` SHA-256 동결 + `pytest` `passed >= 1 & skipped == 0` 1차 게이트 + Python AST 보상해킹 휴리스틱(OS 샌드박스가 아님을 정직 명시)
- **경량 지침**: [GEMINI.md.template](../templates/GEMINI.md.template)에서 매 세션 시작 `nim_status` 의무 호출 폐지, 위임 하한선 `150줄+` 상향, `nim_tdd_batch` 우선 및 재읽기 금지 명문화

---

## 5. 피처별 산출물 및 이력 (`001`–`011`)

| 피처 | 핵심 산출물 | 검증 상태 |
|---|---|---|
| `001-nvidia-nim-worker` | `src/nim_worker/` 코어·MCP 서버·AGY Skill·보안/스로틀/로깅 | PASS |
| `002-init-project-script` | [init-project.sh](../scripts/init-project.sh), [init_helper.py](../scripts/init_helper.py) 무손실·멱등 초기화 | PASS |
| `003-live-workflow-audit` | [audit_quality.py](../scripts/audit_quality.py), [audit-report.md](../specs/003-live-workflow-audit/audit-report.md) (`AUD-001`·`002` 수정) | PASS |
| `004-deep-model-eval` | 33종 스크리닝 + Top 5 심층 평가 [deep-eval-report.md](../specs/004-deep-model-eval/deep-eval-report.md) | PASS |
| `005-github-release-docs` | [README.md](../README.md), [LICENSE](../LICENSE), [PROJECT_OVERVIEW.md](./PROJECT_OVERVIEW.md), [VERIFICATION_AND_AUDIT.md](./VERIFICATION_AND_AUDIT.md) | PASS |
| `006-token-savings-eval` | [token_audit.py](../scripts/token_audit.py), [token-savings-report.md](../specs/006-token-savings-eval/token-savings-report.md) | PASS |
| `007-worker-token-efficiency` | [quality_gate.py](../src/nim_worker/quality_gate.py), `nim_tdd_batch`, Provider-Agnostic 프로필, [efficiency-benchmark-report.md](../specs/007-worker-token-efficiency/efficiency-benchmark-report.md) | PASS |
| `008-classroom-lab-guide` | [CLASSROOM_LAB_GUIDE.md](./CLASSROOM_LAB_GUIDE.md) (환경 구성 → Spec Kit → `/speckit-implement` 실습 교안) | PASS |
| `009-readonly-scout` | `.agents/skills/readonly-scout/` (stdlib 전용 v0.1) + [readonly_scout_server.py](../mcp/readonly_scout_server.py) (v0.2 MCP 어댑터) | PASS |
| `010-board-ab-and-privacy-reality` | [BOARD_AB_AND_PRIVACY_REALITY.md](./BOARD_AB_AND_PRIVACY_REALITY.md) (`case-07` 비용 역전 + 코드 비노출 한계 검증 SSOT) | PASS |
| `011-rag-toolkit-batch-ab` | [benchmarks/case-08-rag-toolkit-ab/](../benchmarks/case-08-rag-toolkit-ab/), [RAG_TOOLKIT_AB_REPORT.md](./RAG_TOOLKIT_AB_REPORT.md), [results_summary.json](../specs/011-rag-toolkit-batch-ab/results_summary.json) (`-57.45% ~ -61.30%`, `Go`) | **110 passed / Converged** |

---

## 6. 수업 및 실무 바로 적용 가이드

- **20명 훈련생 무하드웨어 실습**: 개인별 `NVIDIA_API_KEY` (`nim` 프로필, `qwen/qwen4-35b-a3b`) 또는 개인별 `GROQ_API_KEY` (`groq` 프로필, `qwen/qwen3.8-27b`, `max_tokens_cap=2048`, `8.0s`)
- **팀 GPU 서버(RTX 3060 12GB) RAG·보안 실습/실무**: `team_gpu` 프로필 (`allow_private_lan_http: true`, `api_key_required: false`, `gemma4`, `reasoning_effort="none"`) → **워커 생성 트래픽 0바이트(프론티어·테스트·명세는 별도)**
- **수업 현장 재현 명령 (오프라인, API 키 불필요)**:

  ```bash
  .venv/bin/pytest -q
  .venv/bin/python scripts/token_audit.py --case04-dir <case04_dir> --long-context-batch --markdown-out report.md
  ```
