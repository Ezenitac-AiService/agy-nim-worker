# agy-nim-worker

Antigravity(`agy` CLI + 앱/IDE) 및 GitHub Spec Kit TDD 워크플로우에서 **기존 로컬 LLM 워커와 완전히 분리된 단독 OpenAI-호환 TDD 워커(NVIDIA NIM · Groq · 로컬/LAN `team_gpu`, stdio MCP 서버 + AGY Skill)** 와 **읽기 전용 탐색 도우미(`readonly-scout`)**, **새 프로젝트 초기화 자동화(`scripts/init-project.sh`)** 를 제공하는 독립 프로젝트입니다.

> **안내 (MIT · 교육용 · AS IS · 유지보수 미제공)**: 본 프로젝트는 학습·연구용으로 [MIT License](LICENSE) 하에 **"있는 그대로(AS IS)"** 공개되었으며, 별도의 유지보수나 기술 지원을 제공하지 않습니다.
>
> **한눈에 보는 추천 읽기 순서**
> 1. **훈련생/실습 시작**: [실전 실습 안내서 (`docs/CLASSROOM_LAB_GUIDE.md`)](docs/CLASSROOM_LAB_GUIDE.md) · [5분 치트시트](docs/CLASSROOM_QUICKSTART.md)
> 2. **언제 위임하고 언제 단독 처리할까? (실측 3사례)**: [강결합 역전 & 보안 한계 정본 (`BOARD_AB_AND_PRIVACY_REALITY.md`)](docs/BOARD_AB_AND_PRIVACY_REALITY.md) · [독립 4-모듈 RAG 툴킷 (`-57.45% ~ -61.30%`, `Go`)](docs/RAG_TOOLKIT_AB_REPORT.md)
> 3. **아키텍처·전체 이력(`001`–`011`)**: [아키텍처 개요 (`PROJECT_OVERVIEW.md`)](docs/PROJECT_OVERVIEW.md) · [최종 결과 보고서 (`FINAL_PROJECT_REPORT.md`)](docs/FINAL_PROJECT_REPORT.md)

---

## 1. 핵심 역할 분담 (Frontier vs. NIM Worker)

- **프론티어 모델 (`agy`)**: 사양 정의(`/speckit-specify`), 명확화(`/speckit-clarify`), 계획(`/speckit-plan`), 태스크 분해(`/speckit-tasks`), 실패 테스트 작성(`[TEST]`, TDD Red), `git diff` 기반 리뷰 전담.
- **NVIDIA NIM 워커 (`nim-worker`)**: 실패 테스트를 통과시키는 자율 구현 루프(`[IMPL]`, TDD Green, 최대 3회) 및 파일 단위 보일러플레이트 생성 전담.
- **컨텍스트 절약**: 전체 소스 코드를 프론티어 컨텍스트에 올리지 않고 파일 경로, `diff_stat`, 토큰/지연 요약만 교환합니다.

---

## 2. 디렉터리 구조

```text
agy-nim-worker/
├── src/nim_worker/                   # 공통 worker_core, stdio MCP 서버, 설정 병합기
│   ├── config.py                     # WorkerConfig & Provider-Agnostic 프로필 (nim/groq/local/team_gpu)
│   ├── credentials.py                # 도메인 격리 키 로드 (NVIDIA 키 *.nvidia.com 전용, 0600 & 마스킹)
│   ├── quality_gate.py               # SHA-256 테스트 동결, pytest 통과/스킵 게이트, AST 보상해킹 탐지, <=1KB 요약
│   ├── security.py                   # repo_root 탈출/심볼릭 링크/민감 파일/명령 화이트리스트 차단
│   ├── throttle.py                   # fcntl.flock 슬롯 예약 (기본 2.0초, 40 RPM 보호)
│   ├── client.py                     # OpenAI 호환 클라이언트 (429 백오프, 413 TPM 안내, max_tokens_cap, User-Agent)
│   ├── usage_log.py                  # ~/.local/state/nim-worker/usage.jsonl (시크릿/코드 미기록)
│   ├── core.py                       # run_status, run_ask, run_tdd_green, run_tdd_batch
│   ├── mcp_server.py                 # stdio MCP 서버 (nim_status, nim_ask, nim_tdd_green, nim_tdd_batch)
│   └── mcp_register.py               # ~/.gemini/config/mcp_config.json 백업 및 비파괴 병합
├── mcp/
│   └── readonly_scout_server.py      # 선택형 v0.2 stdio MCP 어댑터 (readonly-scout)
├── benchmarks/
│   ├── ab_tasks.md                   # readonly-scout A/B 평가 시트 (009)
│   └── case-08-rag-toolkit-ab/       # 독립 4-모듈 RAG 툴킷 재현 픽스처 (빈 스텁 + 동결 테스트)
├── .agents/skills/
│   ├── nim-worker/                   # 단독 AGY Skill (SKILL.md + scripts/nim_worker.py)
│   └── readonly-scout/               # stdlib 전용 탐색·로그 압축 스킬 (009)
├── scripts/
│   ├── init-project.sh               # 새 프로젝트 무손실·멱등 초기화 및 스모크 스크립트
│   ├── init_helper.py                # 리터럴 치환, realpath 가드, diff 스테이징, 화이트리스트 점검
│   ├── audit_quality.py              # AST 기반 정적 코드 품질 판정기 (0..100)
│   └── token_audit.py                # 오프라인 A/B · 100k+ 배치 토큰 감사 및 수업용 리포트 생성기
├── templates/                        # 재사용 템플릿 (GEMINI.md, constitution-tdd, pre-commit)
├── docs/                             # 아키텍처, 실습 안내서, 실측 보고서, 보안 한계 정본 (7종)
├── specs/                            # 001~011 Spec Kit 설계·태스크·감사·실측 리포트 이력
└── tests/                            # 오프라인 4계층 자동 테스트 (110 tests)
```

---

## 3. 빠른 시작 (Quickstart)

### 3.1 격리 환경 설치 및 오프라인 테스트 (API 키 불필요)

```bash
uv venv --python 3.12 .venv
uv pip install -e ".[dev]" --python .venv/bin/python
.venv/bin/pytest -q
```

### 3.2 인증 키 설정 (권한 `0600` 필수)

```bash
mkdir -p ~/.config/nim-worker
printf '%s\n' "$YOUR_NVIDIA_API_KEY" > ~/.config/nim-worker/api_key
chmod 600 ~/.config/nim-worker/api_key
```

> `0600`보다 넓은 권한(예: `0644`)이면 워커가 보안을 위해 즉시 키 로드를 거부합니다. macOS `zsh`/Linux 안전 입력(`read -rs`) 및 3종 프로필(`nim`/`groq`/`team_gpu`) `config.json` 예시는 [docs/CLASSROOM_LAB_GUIDE.md](docs/CLASSROOM_LAB_GUIDE.md) 1.2절을 참고하세요.

### 3.3 MCP 등록 (비파괴 백업 + 병합)

```bash
# 1) 드라이런 미리보기
.venv/bin/python -m nim_worker.mcp_register --dry-run --python-exe "$(pwd)/.venv/bin/python"

# 2) 백업 후 ~/.gemini/config/mcp_config.json 병합
.venv/bin/python -m nim_worker.mcp_register --python-exe "$(pwd)/.venv/bin/python"
agy mcp list
```

### 3.4 새 프로젝트 원커맨드 초기화 (`scripts/init-project.sh`)

```bash
# 변경 없이 미리보기
./scripts/init-project.sh /path/to/new-project --init-git --test-cmd "pytest -q" --non-interactive --dry-run

# 실제 적용 (기존 파일 무손실 보존 + 충돌 시 .nim-worker-init/MERGE_GUIDE.md 생성)
./scripts/init-project.sh /path/to/new-project --init-git --test-cmd "pytest -q" --non-interactive
```

---

## 4. 실측 기반 모델 추천 요약

33종 모델 1차 스크리닝 및 Top 5 심층 평가(기본·긴 코드·대용량 컨텍스트·추론/비추론 비교) 결과입니다. 상세 수치는 [docs/VERIFICATION_AND_AUDIT.md](docs/VERIFICATION_AND_AUDIT.md)를 참고하세요.

| 역할 | 권장 모델 | 권장 모드 | 핵심 근거 |
|---|---|---|---|
| **주력 (Primary & Large-Context)** | `qwen/qwen4-35b-a3b` | 기본 `non-reasoning` (복합 시 `reasoning`) | 추론·비추론 6/6 `pass@1` 100%, 대용량 컨텍스트 `1.6s`, 긴 코드 `q=100` |
| **고속 긴 코드/보일러플레이트** | `thinkingmachines/inkling-2-mini` | `non-reasoning` 전용 | 비추론 3/3 `pass@1`, 긴 코드 `9.5s` 최속 (`q=100`) |
| **추론 모드 토큰 효율 특화** | `z-ai/glm-5.3-flash` | `reasoning` 전용 | 추론 3/3 `pass@1`, 최소 출력 토큰 *(비추론 모드 4096 빈 응답 주의)* |

### 4.2 실측 토큰 절감(3-태스크 배치 A/B) & 3종 백엔드 · 5개 모델 비교 (`006`–`007`)

동일한 3개 모듈(`task_lru.py` + `order_engine.py` + `billing_service.py` + `ctx_01..04`) 기준 `agy --output-format json` 실측 A/B에서 **`nim_tdd_batch` 1회 호출(무재읽기, `180s` 5분 캐시 TTL 안전 마진)** 은 프론티어 단독 배치 대비 **출력 토큰 `-82.97%` (`3,953 → 673`), 사고 토큰 `-83.82%`, 캐시 읽기 `-78.58%`, 실질 과금 지수 `-31.68%`** 를 절감했습니다(독립 `pytest` 양쪽 모두 `3 passed`).

| 프로필 | 모델 / 핵심 옵션 | `network_scope` | 3-태스크 통과 (시도) | 소요 시간 | 워커 토큰 | 경고 수 | 클라우드 전송 |
|---|---|---|:---:|---:|---:|---:|:---:|
| **`nim`** | `qwen/qwen4-35b-a3b` | `public_https` | **3/3 PASS** (`1/1/1`) | 70.19s (`agy` 포함) | ~5,500 | **0** | 원격(민감 차단) |
| **`groq`** | `qwen/qwen3.8-27b` (`cap=2048`, `8.0s`) | `public_https` | **3/3 PASS** (`1/1/1`) | 24.97s | **4,116 (최소)** | 2 | 원격(민감 차단) |
| **`groq`** | `openai/gpt-oss-20b` (`cap=2048`, `8.0s`) | `public_https` | **3/3 PASS** (`1/1/1`) | **24.51s (최속)** | 5,713 | 1 | 원격(민감 차단) |
| **`groq`** | `openai/gpt-oss-120b` (`cap=2048`, `8.0s`) | `public_https` | **3/3 PASS** (`1/1/1`) | 27.21s | 6,001 | 1 | 원격(민감 차단) |
| **`team_gpu`** | `gemma4` 12B (`reasoning_effort="none"`, RTX 3060) | **`private_lan`** | **3/3 PASS** (`1/2/1` 자가수정) | **69.05s** | 7,262 | **0** | **워커 트래픽 0바이트 (사내 LAN)** |

> **중요 실측 대조 & 보안 경계 (`010`)**
> - **독립 배치(`case-06-batch-ab`)**: `-31.68%` 가중 비용 절감 (`70.19s`).
> - **강결합 웹앱(`case-07-board-ab`, `gemini-helium-medium`)**: 순차 `nim_ask` 왕복 및 5분 캐시 TTL 초과(`403.74s` vs `40.72s`)로 **`+13.59% ~ +24.10%` 비용 역전**(9.9배 느림).
> - **독립 4모듈 RAG 툴킷(`case-08-rag-toolkit-ab`, `gemini-helium-medium`)**: **Skill CLI `tdd-batch` (`nim`, `non-reasoning`) 14/14 PASS (`164.00s <= 180s`, 1,117줄) — 가중 비용 `-57.45% ~ -61.30%` 절감 (`Go`)**; `team_gpu`(`gemma4`) 12/14 PASS (`370.94s`, 워커 생성 트래픽 0바이트) ([상세](docs/RAG_TOOLKIT_AB_REPORT.md)).
> - **보안 경계**: `local`/`team_gpu`는 **워커 생성 트래픽 0바이트(프론티어·테스트·명세는 별도)**를 의미하며, 프론티어 에이전트의 파일 읽기 차단을 OS 수준으로 강제하지 않습니다.
> - 상세 정본: [docs/BOARD_AB_AND_PRIVACY_REALITY.md](docs/BOARD_AB_AND_PRIVACY_REALITY.md)

---

## 5. 상세 문서

- **독립 4-모듈 RAG 툴킷 실측 리포트 (`011`, `-57.45% ~ -61.30%`, `Go`)**: [docs/RAG_TOOLKIT_AB_REPORT.md](docs/RAG_TOOLKIT_AB_REPORT.md)
- **재현용 `case-08` 픽스처 (빈 스텁 + 동결 테스트 + `run_benchmark.py`)**: [benchmarks/case-08-rag-toolkit-ab/](benchmarks/case-08-rag-toolkit-ab/)
- **`case-08` 통합 실측 결과 JSON (단일 정본)**: [specs/011-rag-toolkit-batch-ab/results_summary.json](specs/011-rag-toolkit-batch-ab/results_summary.json)
- **실측 비용 역전 검증 & 코드 비노출 현실 정본 (`010`)**: [docs/BOARD_AB_AND_PRIVACY_REALITY.md](docs/BOARD_AB_AND_PRIVACY_REALITY.md)
- **훈련생 실전 실습 안내서 (환경 구성 → Spec Kit → `/speckit-implement` 워커 호출 전체 흐름)**: [docs/CLASSROOM_LAB_GUIDE.md](docs/CLASSROOM_LAB_GUIDE.md)
- **훈련생 5분 실습 치트시트 (`nim` · `groq` · `team_gpu`)**: [docs/CLASSROOM_QUICKSTART.md](docs/CLASSROOM_QUICKSTART.md)
- **전체 프로젝트 최종 결과 보고서 (`001`–`011` 종합)**: [docs/FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md)
- **프로젝트 아키텍처 및 보안 설계**: [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md)
- **검토·검증·분석 및 모델 벤치마크 종합**: [docs/VERIFICATION_AND_AUDIT.md](docs/VERIFICATION_AND_AUDIT.md)
- **프론티어 vs 워커 토큰 절감 실증 리포트 (`006`)**: [specs/006-token-savings-eval/token-savings-report.md](specs/006-token-savings-eval/token-savings-report.md)
- **배치 효율·100k+ 캐시 TTL·3종 백엔드 실측 리포트 (`007`)**: [specs/007-worker-token-efficiency/efficiency-benchmark-report.md](specs/007-worker-token-efficiency/efficiency-benchmark-report.md)
- **프로젝트 헌법 (v1.2.1 · 11대 원칙)**: [.specify/memory/constitution.md](.specify/memory/constitution.md)
- **라이선스 및 면책 고지**: [LICENSE](LICENSE)
