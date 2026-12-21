# agy-nim-worker

Antigravity(`agy` CLI + 앱/IDE) 및 GitHub Spec Kit TDD 워크플로우에서 **기존 로컬 LLM 워커와 완전히 분리된 단독 OpenAI-호환 TDD 워커(NVIDIA NIM · Groq · 로컬/LAN `team_gpu`)** 와 읽기 전용 탐색 도우미(`readonly-scout`), 새 프로젝트 초기화 자동화(`scripts/init-project.sh`)를 제공하는 독립 프로젝트입니다.

[![Release](https://img.shields.io/badge/release-v1.0.0-blue?style=flat)](https://github.com/Ezenitac-AiService/agy-nim-worker/releases/tag/v1.0.0)
[![Python](https://img.shields.io/badge/python-3.12%2B-3776AB?style=flat&logo=python&logoColor=white)](pyproject.toml)
[![Tests](https://img.shields.io/badge/tests-pytest%20(offline)-2ea44f?style=flat)](#3-설치)
[![License](https://img.shields.io/badge/license-MIT-yellow?style=flat)](LICENSE)
[![Scope](https://img.shields.io/badge/scope-educational%20%C2%B7%20AS%20IS-lightgrey?style=flat)](#8-라이선스)

> **안내 (MIT · 교육용 · AS IS · 유지보수 미제공)**: 본 프로젝트는 학습·연구용으로 [MIT License](LICENSE) 하에 **있는 그대로(AS IS)** 공개되었으며, 별도의 유지보수나 기술 지원을 제공하지 않습니다.

## 목차

- [1. 배경 및 핵심 실측 결론](#1-배경-및-핵심-실측-결론)
- [2. 보안 및 프라이버시 경계](#2-보안-및-프라이버시-경계)
- [3. 설치](#3-설치)
- [4. 사용법](#4-사용법)
- [5. 역할 분담 및 디렉터리 구조](#5-역할-분담-및-디렉터리-구조)
- [6. 모델 및 백엔드 벤치마크](#6-모델-및-백엔드-벤치마크)
- [7. 상세 문서](#7-상세-문서)
- [8. 라이선스](#8-라이선스)

---

## 1. 배경 및 핵심 실측 결론

GPU 제약 환경(예: GTX 960 2GB)의 20명 정원 실습과 사내 로컬/LAN GPU 활용을 단일 OpenAI-호환 워커로 통합하고, **언제 워커 위임이 이득이고 언제 손해인지**를 동일 모델(`gemini-helium-medium`) 통제 A/B 실험으로 검증했습니다.

| 실험 ID | 작업 구조 | 실행 경로 | 가중 비용 변화 (B vs A) | 벽시계 시간 | 판정 |
|---|---|---|---:|---:|:---:|
| **`case-06-batch-ab`** | 독립 3모듈 + 분리 테스트 | `nim_tdd_batch` | **`-31.68%` 절감** | `70.19s` vs `23.32s` | **`Go`** |
| **`case-07-board-ab`** | 강결합 웹앱 5파일 + 단일 공유 테스트 | `nim_ask` 4회 순차 | **`+13.59% ~ +24.10%` 역전** | `403.74s` vs `40.72s` | 단독 유리 |
| **`case-08-rag-toolkit-ab`** | 독립 4모듈(932~1,117줄) + 분리 테스트 | **Skill CLI `tdd-batch`** (`nim`) | **`-57.45% ~ -61.30%` 절감** | **`164.00s`** vs `86.10s` | **`Go`** |

### 한눈에 보는 추천 읽기 순서

1. **훈련생·실습 시작**: [실전 실습 안내서 (`docs/CLASSROOM_LAB_GUIDE.md`)](docs/CLASSROOM_LAB_GUIDE.md) · [5분 치트시트 (`docs/CLASSROOM_QUICKSTART.md`)](docs/CLASSROOM_QUICKSTART.md)
2. **실측 역전·보안 경계 확인**: [비용 역전 및 코드 비노출 현실 정본 (`docs/BOARD_AB_AND_PRIVACY_REALITY.md`)](docs/BOARD_AB_AND_PRIVACY_REALITY.md)
3. **대형 독립 배치 실측 확인**: [독립 4-모듈 RAG 툴킷 A/B 리포트 (`docs/RAG_TOOLKIT_AB_REPORT.md`)](docs/RAG_TOOLKIT_AB_REPORT.md)

---

## 2. 보안 및 프라이버시 경계

- **정확한 보장 범위**: `local` / `team_gpu` 프로필은 **워커 생성 트래픽 0바이트** (프론티어·테스트·명세는 별도)를 의미하며, 프론티어 에이전트의 파일 열람을 OS 권한 수준으로 차단하지 않습니다.
- **실행·자격증명 안전**: `repo_root` 외부 탈출·심볼릭 링크·민감 파일 패턴 차단, `shell=False` 화이트리스트 실행, `0600` 키 권한 강제, `NVIDIA_API_KEY`의 `*.nvidia.com` 도메인 격리를 기본 적용합니다.
- **전체 비노출이 필요한 경우**: 실행 평면과 추론 평면 모두 공인 egress를 차단한 에어갭/VPC 환경 또는 엔터프라이즈 ZDR/VPC 모델을 사용하세요. 상세 분석: [docs/BOARD_AB_AND_PRIVACY_REALITY.md](docs/BOARD_AB_AND_PRIVACY_REALITY.md)

---

## 3. 설치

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

---

## 4. 사용법

### 4.1 새 프로젝트 원커맨드 초기화 (`scripts/init-project.sh`)

```bash
# 변경 없이 미리보기
./scripts/init-project.sh /path/to/new-project --init-git --test-cmd "pytest -q" --non-interactive --dry-run

# 실제 적용 (기존 파일 무손실 보존 + 충돌 시 .nim-worker-init/MERGE_GUIDE.md 생성)
./scripts/init-project.sh /path/to/new-project --init-git --test-cmd "pytest -q" --non-interactive
```

### 4.2 `MCP` vs `Skill CLI` 선택 기준

- **소·중형 배치 (2~3개 태스크)**: `agy`에서 `/speckit-implement` 실행 시 MCP `nim_tdd_batch` 자동 호출 (`180s` 안전 마진)
- **대형 독립 배치 (4개 이상 모듈)**: `agy` MCP 클라이언트의 기본 3분(`3m0s`) 하드 타임아웃을 피하기 위해 **Skill CLI** 단일 호출 사용

```bash
.venv/bin/python .agents/skills/nim-worker/scripts/nim_worker.py tdd-batch \
  --tasks-file tasks.json --repo-root . --profile nim --batch-timeout 360
```

> **주의**: `--tasks-file`에는 `{"tasks": [...]}` 래핑 객체가 아니라 **베어 JSON 배열(`[...]`)** 형식을 전달해야 합니다.

---

## 5. 역할 분담 및 디렉터리 구조

- **프론티어 모델 (`agy`)**: 사양 정의(`/speckit-specify`), 명확화(`/speckit-clarify`), 계획(`/speckit-plan`), 태스크 분해(`/speckit-tasks`), 실패 테스트 작성(`[TEST]`, TDD Red), 체크포인트 리뷰 전담.
- **워커 (`nim-worker`)**: 명확한 실패 테스트를 통과시키는 자율 구현 루프(`[IMPL]`, TDD Green, 최대 3회) 및 독립 대량 배치 생성 전담.
- **컨텍스트 규율**: 성공 시 `<=1KB` `quality_gate` 요약(`diff_stat`, 공개 심볼, 경고 수)만 반환해 불필요한 파일 재읽기를 억제합니다.

<details>
<summary>상세 디렉터리 구조 펼치기 (<code>src/</code> · <code>mcp/</code> · <code>benchmarks/</code> · <code>specs/</code> · <code>tests/</code>)</summary>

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
├── specs/                            # 001~012 Spec Kit 설계·태스크·감사·실측 리포트 이력
└── tests/                            # 오프라인 4계층 자동 테스트 (unit/integration/contract/e2e)
```

</details>

---

## 6. 모델 및 백엔드 벤치마크

### 6.1 실측 기반 모델 추천 (`004` 33종 스크리닝 · Top 5 심층 평가)

| 역할 | 권장 모델 | 권장 모드 | 핵심 근거 |
|---|---|---|---|
| **주력 (Primary & Large-Context)** | `qwen/qwen4-35b-a3b` | 기본 `non-reasoning` | 추론·비추론 6/6 `pass@1` 100%, 대용량 컨텍스트 `1.6s`, 긴 코드 `q=100` |
| **고속 긴 코드/보일러플레이트** | `thinkingmachines/inkling-2-mini` | `non-reasoning` 전용 | 비추론 3/3 `pass@1`, 긴 코드 `9.5s` 최속 (`q=100`) |
| **추론 모드 토큰 효율 특화** | `z-ai/glm-5.3-flash` | `reasoning` 전용 | 추론 3/3 `pass@1`, 최소 출력 토큰 *(비추론 모드 4096 빈 응답 주의)* |

### 6.2 3종 백엔드 · 5개 모델 3-태스크 배치 비교 (`007`)

| 프로필 | 모델 / 핵심 옵션 | `network_scope` | 통과 (시도) | 소요 시간 | 워커 토큰 | 경고 | 전송 범위 |
|---|---|---|:---:|---:|---:|---:|:---:|
| **`nim`** | `qwen/qwen4-35b-a3b` | `public_https` | **3/3 PASS** (`1/1/1`) | 70.19s (`agy` 포함) | ~5,500 | **0** | 원격(민감 차단) |
| **`groq`** | `qwen/qwen3.8-27b` (`cap=2048`, `8.0s`) | `public_https` | **3/3 PASS** (`1/1/1`) | 24.97s | **4,116** | 2 | 원격(민감 차단) |
| **`groq`** | `openai/gpt-oss-20b` (`cap=2048`, `8.0s`) | `public_https` | **3/3 PASS** (`1/1/1`) | **24.51s** | 5,713 | 1 | 원격(민감 차단) |
| **`groq`** | `openai/gpt-oss-120b` (`cap=2048`, `8.0s`) | `public_https` | **3/3 PASS** (`1/1/1`) | 27.21s | 6,001 | 1 | 원격(민감 차단) |
| **`team_gpu`** | `gemma4` 12B (`reasoning_effort="none"`) | **`private_lan`** | **3/3 PASS** (`1/2/1`) | 69.05s | 7,262 | **0** | **워커 트래픽 0바이트** |

---

## 7. 상세 문서

- **독립 4-모듈 RAG 툴킷 실측 리포트 (`011`)**: [docs/RAG_TOOLKIT_AB_REPORT.md](docs/RAG_TOOLKIT_AB_REPORT.md)
- **재현용 `case-08` 픽스처**: [benchmarks/case-08-rag-toolkit-ab/](benchmarks/case-08-rag-toolkit-ab/)
- **`case-08` 통합 실측 결과 JSON (정본)**: [specs/011-rag-toolkit-batch-ab/results_summary.json](specs/011-rag-toolkit-batch-ab/results_summary.json)
- **실측 비용 역전 검증 & 코드 비노출 현실 정본 (`010`)**: [docs/BOARD_AB_AND_PRIVACY_REALITY.md](docs/BOARD_AB_AND_PRIVACY_REALITY.md)
- **훈련생 실전 실습 안내서 (`008`)**: [docs/CLASSROOM_LAB_GUIDE.md](docs/CLASSROOM_LAB_GUIDE.md)
- **훈련생 5분 실습 치트시트**: [docs/CLASSROOM_QUICKSTART.md](docs/CLASSROOM_QUICKSTART.md)
- **전체 프로젝트 최종 결과 보고서 (`001`–`011`)**: [docs/FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md)
- **프로젝트 아키텍처 및 보안 설계**: [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md)
- **검토·검증·분석 및 모델 벤치마크 종합**: [docs/VERIFICATION_AND_AUDIT.md](docs/VERIFICATION_AND_AUDIT.md)
- **토큰 절감 실증 리포트 (`006`)**: [specs/006-token-savings-eval/token-savings-report.md](specs/006-token-savings-eval/token-savings-report.md)
- **배치 효율·100k+ 캐시 TTL 리포트 (`007`)**: [specs/007-worker-token-efficiency/efficiency-benchmark-report.md](specs/007-worker-token-efficiency/efficiency-benchmark-report.md)
- **프로젝트 헌법 (`v1.2.1` · 11대 원칙)**: [.specify/memory/constitution.md](.specify/memory/constitution.md)

---

## 8. 라이선스

[MIT License](LICENSE) — 교육·연구 목적으로 **있는 그대로(AS IS)** 제공되며, 별도의 유지보수나 기술 지원을 제공하지 않습니다.
