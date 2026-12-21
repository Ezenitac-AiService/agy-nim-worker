# Spec Kit + OpenAI-호환 워커 실전 실습 안내서 (`CLASSROOM_LAB_GUIDE`)

> **이 문서의 목적**: [5분 빠른 시작 치트시트](./CLASSROOM_QUICKSTART.md)의 핵심 요약만으로는 헷갈리기 쉬운 **“환경 구성 → `init-project.sh` → `/speckit-specify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`에서 워커가 실제로 어떻게 호출되고 확인되는가?”** 를 처음부터 끝까지 실습으로 안내합니다.

---

## 1. 사전 환경 구성 & 새 프로젝트 초기화

### 1.1 워커 본체 설치 및 오프라인 테스트 (최초 1회)

```bash
git clone https://github.com/Ezenitac-AiService/agy-nim-worker.git
cd agy-nim-worker
uv venv --python 3.12 .venv
uv pip install -e ".[dev]" --python .venv/bin/python
.venv/bin/pytest -q   # 110 tests 전체 통과 확인
```

### 1.2 개인 API 키 `0600` 저장 & 3종 프로필 설정 (`~/.config/nim-worker/`)

> **중요**: 키 값은 채팅창·Git·`config.json`에 절대 적지 마세요.

```zsh
# macOS zsh 기준 (Linux/WSL은 read -rs -p 사용)
mkdir -p ~/.config/nim-worker && chmod 700 ~/.config/nim-worker

# (실습용 1) NVIDIA NIM 키 저장
read -rs "K?NVIDIA API Key: " && printf '%s\n' "$K" > ~/.config/nim-worker/api_key && unset K && chmod 600 ~/.config/nim-worker/api_key && echo "\nSaved NIM"

# (실습용 2 - 선택) Groq 키 저장
read -rs "K?Groq API Key: " && printf '%s\n' "$K" > ~/.config/nim-worker/groq_api_key && unset K && chmod 600 ~/.config/nim-worker/groq_api_key && echo "\nSaved Groq"
```

`~/.config/nim-worker/config.json`을 생성해 `nim` / `groq` / `team_gpu` 프로필을 등록합니다(팀 GPU IP는 강사가 안내한 사내 IP로 변경).

```json
{
  "active_profile": "nim",
  "profiles": {
    "nim": {
      "base_url": "https://integrate.api.nvidia.com/v1",
      "default_model": "qwen/qwen4-35b-a3b",
      "min_interval_seconds": 2.0
    },
    "groq": {
      "base_url": "https://api.groq.com/openai/v1",
      "default_model": "qwen/qwen3.8-27b",
      "api_key_env": "GROQ_API_KEY",
      "min_interval_seconds": 8.0,
      "max_tokens_cap": 2048
    },
    "team_gpu": {
      "base_url": "http://192.168.x.x:11434/v1",
      "default_model": "gemma4",
      "api_key_required": false,
      "allow_private_lan_http": true,
      "min_interval_seconds": 0.0,
      "timeout_seconds": 120.0
    }
  }
}
```

MCP 서버 등록(최초 1회):

```bash
.venv/bin/python -m nim_worker.mcp_register --python-exe "$(pwd)/.venv/bin/python"
agy mcp list   # nim-worker 등록 확인
```

### 1.3 새 실습 프로젝트 초기화 (`init-project.sh`) + **`pytest` 환경 준비**

새 실습 프로젝트를 만들고 `init-project.sh`를 실행하면, 그 프로젝트 안에 `GEMINI.md`, `.specify/`, `.agents/skills/nim-worker/`, `.git/hooks/pre-commit`이 자동으로 배치됩니다.

```bash
# 1) 새 실습 폴더 생성 및 초기화
mkdir -p ../my-lab-app
./scripts/init-project.sh ../my-lab-app --init-git --test-cmd "pytest -q" --non-interactive

# 2) [필수] 새 프로젝트 안에 pytest 가상환경 만들기 (빠뜨리면 pytest: command not found 발생)
cd ../my-lab-app
uv venv --python 3.12 .venv
uv pip install pytest --python .venv/bin/python
```

---

## 2. 핵심 원리: `/speckit-implement` 실행 시 워커는 어떻게 호출되는가?

훈련생들이 가장 많이 묻는 질문은 이것입니다.  
> **“스펙·계획·태스크를 다 만들고 나면, 내가 터미널에서 `nim_worker.py`를 직접 실행해야 하나요? 아니면 `/speckit-implement`만 치면 되나요?”**

**답: `/speckit-implement`만 실행하면 됩니다.** `init-project.sh`가 새 프로젝트 루트에 심어 둔 [GEMINI.md](../templates/GEMINI.md.template)와 [SKILL.md](../.agents/skills/nim-worker/SKILL.md), 그리고 등록된 `nim-worker` MCP 서버가 연결되어 있기 때문입니다.

```mermaid
sequenceDiagram
    actor T as 훈련생
    participant F as 프론티어 에이전트 (agy)
    participant W as nim-worker (MCP / Skill CLI)
    participant B as 백엔드 (NIM / Groq / team_gpu)

    T->>F: /speckit-implement 실행
    Note over F: GEMINI.md 규칙 로드<br/>(소형<150줄=직접 / 배치·150줄+=위임)
    F->>F: [TEST] 실패 테스트(Red) 직접 작성 & 실패 확인
    alt 소형 수정 (<150줄) / 설정 / 디버깅
        F->>F: 프론티어가 직접 구현 & pytest 통과 확인
    else 150줄+ 신규 구현 또는 2~4개 GREEN 배치
        F->>W: nim_tdd_batch(tasks, batch_timeout_seconds=180.0) 자동 호출
        loop 각 태스크 (최대 3회 자가수정)
            W->>B: 테스트 + 명세만 전송 (SHA-256 테스트 동결)
            B-->>W: 구현 코드 반환
            W->>W: pytest 실행 + quality_gate 검사
        end
        W-->>F: <=1KB quality_gate 요약만 반환 (diff_stat, 심볼, 경고, 통과수)
        Note over F: 통과 파일 read_file 금지! 요약으로 수락
    end
    F-->>T: 완료 보고 (통과 결과 + 워커 토큰/요약)
```

### 2.1 워커를 부르는 3가지 경로 (상황별 선택)

| 경로 | 언제 쓰는가? | 실행 방법 |
|---|---|---|
| **① 기본 자동 위임** | 일반적인 Spec Kit 실습 | 채팅창에 `/speckit-implement` 입력 (`GEMINI.md` 규칙에 따라 `150줄+`·배치 태스크만 자동 위임) |
| **② 확실한 위임 유도 (추천)** | 프론티어가 코드를 작게 쪼개 혼자 다 짜버리는 걸 막고 워커 동작을 꼭 보고 싶을 때 | `/speckit-implement [IMPL] 태스크는 GEMINI.md 규칙에 따라 nim_tdd_batch로 위임하고, 통과 후 생성 파일 read_file 하지 마.` |
| **③ 수동 Skill CLI 폴백** | MCP가 미등록 상태이거나 특정 프로필(`groq`, `team_gpu`)을 터미널에서 직접 시험할 때 | 아래 `tdd-batch` 명령 직접 실행 |

수동 CLI 폴백 예시 (새 프로젝트 루트에서 실행, `agy-nim-worker` 경로는 본인 환경에 맞게 지정):

```bash
.venv/bin/python .agents/skills/nim-worker/scripts/nim_worker.py tdd-batch \
  --tasks-file tasks.json \
  --repo-root . \
  --batch-timeout 180 \
  --profile nim
```

### 2.2 “워커가 진짜 일했는지” 확인하는 3가지 증거

1. **에이전트 응답 / 도구 호출 내역**: `nim_tdd_batch` 또는 `nim_tdd_green` 호출과 함께 `quality_gate`(통과 테스트 수 `passed_tests`, 요약 크기 `summary_bytes <= 1024`, 경고 `warning_count`)가 표시됩니다.
2. **프론티어의 생성 파일 무재읽기 확인**: 워커 호출 후 프론티어가 생성된 `.py` 파일에 대해 `read_file`을 호출하지 않고 바로 다음 단계로 넘어가면 규칙이 제대로 작동한 것입니다.
3. **로컬 텔레메트리 로그 (`~/.local/state/nim-worker/usage.jsonl`)**: 키 값이나 소스 코드는 기록되지 않고 호출 시각·모델·토큰·지연 시간만 기록됩니다.

```bash
tail -n 5 ~/.local/state/nim-worker/usage.jsonl
```

---

## 3. 1부: 단일 관통 미니 프로젝트 실습 (처음부터 끝까지 따라 하기)

소형 태스크(프론티어 단독)와 `150줄+`/다중 모듈 배치(워커 위임)가 **함께 섞인 주문·할인·정산 미니 엔진**을 만들어 봅니다.  
새로 초기화한 `my-lab-app` 폴더를 Antigravity(`agy`)로 열고 순서대로 입력하세요.

### Stage 1. 사양 작성 (`/speckit-specify`)

```text
/speckit-specify
Python 기반 주문·할인·정산 미니 라이브러리를 만들고 싶어.
1. tax_config.py: 부가세율/기본 상수를 담는 간단한 설정 모듈 (30줄 미만 소형)
2. order_workflow.py: 주문 상태 전이(PENDING -> PAID -> SHIPPED -> DELIVERED / CANCELLED), 재고 차감, 취소 환불 규칙과 유효성 예외를 처리하는 주문 워크플로우 엔진 (150줄 이상)
3. billing_report.py: 다중 주문 목록에 대해 정산 금액(정수 원 단위), 등급별 할인, 부가세 합계, JSON/요약 리포트를 생성하는 정산 모듈 (150줄 이상)
모든 금액 계산은 부동소수점 오차가 없도록 정수(int) 단위로 처리해야 해.
```

### Stage 2. 명확화 (`/speckit-clarify`) & 계획 (`/speckit-plan`)

```text
/speckit-clarify
```

*(질문이 나오면 권장 옵션 `a` 등을 선택해 확정합니다.)*

```text
/speckit-plan
Python 3.12 + pytest만 사용해 외부 의존성 없이 구현하는 계획을 세워줘.
```

### Stage 3. 태스크 분해 (`/speckit-tasks`) & 정합성 점검 (`/speckit-analyze`)

```text
/speckit-tasks
모든 구현([IMPL]) 태스크 앞에 실패하는 테스트([TEST])를 먼저 배치하고,
tax_config.py는 소형이므로 프론티어 단독, order_workflow.py와 billing_report.py는 nim_tdd_batch 배치 위임 대상으로 묶어 줘.
```

기대되는 `tasks.md` 구조 예시:

```markdown
- [ ] T001 [TEST] tests/test_tax_config.py, tests/test_order_workflow.py, tests/test_billing_report.py 실패 테스트 작성 (Red)
- [ ] T002 [IMPL] tax_config.py 구현 (<50줄 — 프론티어 단독 직접 구현)
- [ ] T003 [IMPL] order_workflow.py 및 billing_report.py 구현 (150줄+ 배치 — nim_tdd_batch 1회 위임, 무재읽기)
```

*(선택)* 구현 전 모순 점검:

```text
/speckit-analyze
```

### Stage 4. 구현 실행 (`/speckit-implement`) — 자동 위임 체험

아래 프롬프트를 입력해 프론티어가 `[TEST]`를 먼저 만들고, `T002`는 직접 구현하며, `T003`은 `nim_tdd_batch`로 한 번에 위임하는 과정을 관찰하세요.

```text
/speckit-implement
[TEST] 단계는 직접 작성하고 pytest 실패(Red)를 먼저 확인해 줘.
T002(tax_config.py)는 소형이므로 직접 구현하고,
T003(order_workflow.py, billing_report.py)는 GEMINI.md 규칙에 따라 nim_tdd_batch 1회 호출로 위임해 줘.
워커가 passed=true를 반환하면 생성 파일은 read_file 하지 말고 quality_gate 요약만 보고 완료해 줘.
```

### Stage 5. (선택) 수동 `tdd-batch` 재현용 샘플 (`tasks.json` + 테스트 스니펫)

프론티어가 생성한 환경과 무관하게 **터미널에서 워커 배치 호출만 단독으로 재현**해보고 싶다면 아래 샘플을 사용하세요.

`tests/test_sample_batch.py`:

```python
from tax_config import DEFAULT_TAX_RATE_BPS
from order_calc import calc_order_total_krw

def test_sample_order_calc():
    assert DEFAULT_TAX_RATE_BPS == 1000
    assert calc_order_total_krw(10000, 2, discount_krw=1000) == 20900
```

`tasks.json`:

```json
[
  {
    "task_id": "t1_tax",
    "task_spec": "Define DEFAULT_TAX_RATE_BPS = 1000 in tax_config.py.",
    "target_file": "tax_config.py",
    "test_files": ["tests/test_sample_batch.py"],
    "test_command": "pytest -q tests/test_sample_batch.py"
  },
  {
    "task_id": "t2_calc",
    "task_spec": "Implement calc_order_total_krw(unit_price, qty, discount_krw=0) in order_calc.py using integer math and DEFAULT_TAX_RATE_BPS from tax_config.",
    "target_file": "order_calc.py",
    "test_files": ["tests/test_sample_batch.py"],
    "context_files": ["tax_config.py"],
    "test_command": "pytest -q tests/test_sample_batch.py"
  }
]
```

실행 및 확인:

```bash
.venv/bin/python .agents/skills/nim-worker/scripts/nim_worker.py tdd-batch \
  --tasks-file tasks.json \
  --repo-root . \
  --batch-timeout 180 \
  --profile nim
```

### Stage 6. 최종 수렴 점검 (`/speckit-converge`)

```text
/speckit-converge
```

누락된 요구사항이 `0건`이면 `.venv/bin/pytest -q` 통과 후 커밋합니다.

---

## 4. 2부: 내 프로젝트(ML/DL/LLM/RAG 등) 적용용 범용 프롬프트 템플릿

이제 본인 프로젝트 주제에 맞게 `<...>` 부분만 바꿔 그대로 활용하세요.

1. **초기화**:

   ```bash
   ./scripts/init-project.sh /path/to/<내-프로젝트> --init-git --test-cmd "pytest -q" --non-interactive
   cd /path/to/<내-프로젝트> && uv venv --python 3.12 .venv && uv pip install pytest --python .venv/bin/python
   ```

2. **스펙 정의**:

   ```text
   /speckit-specify
   <프로젝트 목적 2~3줄>
   핵심 모듈:
   - <모듈1>: <역할 및 제약>
   - <모듈2>: <역할 및 제약>
   ```

3. **명확화 → 계획 → 태스크**:

   ```text
   /speckit-clarify
   /speckit-plan <사용할 라이브러리·제약>
   /speckit-tasks 모든 [IMPL] 앞에 [TEST]를 배치하고, 150줄+ 다중 구현은 배치 위임 단위로 묶어 줘.
   ```

4. **구현 & 수렴**:

   ```text
   /speckit-implement [TEST]는 직접 작성하고, 150줄+ 또는 배치 GREEN 태스크는 nim_tdd_batch로 위임 후 read_file 없이 quality_gate 요약으로 검증해 줘.
   /speckit-converge
   ```

---

## 5. 3부: 프로필 전환 실습 (`nim` / `groq` → 사내 LAN `team_gpu`) & 트러블슈팅

### 5.1 백엔드 프로필 전환 방법

- **NVIDIA NIM (`nim`, 기본)**: 긴 코드·다중 배치 실습에 가장 안정적 (`qwen/qwen4-35b-a3b`).
- **Groq 무료 티어 (`groq`, `8,000 TPM` 제약)**:
  - **중요**: 터미널에서 `export GROQ_API_KEY=...`를 실행해도 **이미 실행 중인 Antigravity GUI 앱의 MCP 서버에는 전달되지 않습니다.**
  - GUI MCP로 쓰려면 `~/.zshrc`에 `export GROQ_API_KEY="..."`를 넣은 뒤 앱을 재시작하거나, 터미널에서 아래처럼 Skill CLI로 직접 전달하세요:

    ```zsh
    GROQ_API_KEY="$(cat ~/.config/nim-worker/groq_api_key)" \
      .venv/bin/python .agents/skills/nim-worker/scripts/nim_worker.py tdd-batch \
      --tasks-file tasks.json --repo-root . --profile groq
    ```

- **팀 사내 LAN RTX 3060 (`team_gpu`, 워커 생성 트래픽 0바이트)**:
  - `config.json`에 `"allow_private_lan_http": true`, `"api_key_required": false` 설정
  - Ollama `gemma4` 사용 시 반드시 **`--reasoning-effort none`** (MCP에서는 `reasoning_effort="none"`)을 지정해 추론 토큰 과다 생성을 끄면 약 10배 빨라집니다(**워커 생성 트래픽 0바이트(프론티어·테스트·명세는 별도)**).

    ```bash
    .venv/bin/python .agents/skills/nim-worker/scripts/nim_worker.py tdd-batch \
      --tasks-file tasks.json --repo-root . --profile team_gpu --reasoning-effort none
    ```

### 5.2 현장 트러블슈팅 6종

| 증상 | 원인 | 해결 방법 |
|---|---|---|
| `pytest: command not found` | `init-project.sh` 후 새 프로젝트에 `pytest` 미설치 | `uv venv .venv && uv pip install pytest --python .venv/bin/python` 실행 |
| 프론티어가 워커를 안 부르고 직접 구현함 | 작업이 `150줄 미만`이거나 소규모 수정임(정상 동작), 또는 힌트 미지정 | 150줄+ / 2–4개 배치일 때 `nim_tdd_batch로 위임` 힌트를 1줄 추가하거나 수동 `tdd-batch` 실행 |
| `Permission denied` / `Invalid permissions 0644` | API 키 파일 권한이 너무 넓음 | `chmod 600 ~/.config/nim-worker/api_key` (및 `groq_api_key`) 실행 |
| `HTTP 413` 또는 `429` (Groq) | Groq `8,000 TPM` 한도 초과 | `config.json`의 `groq` 프로필에 `"max_tokens_cap": 2048`, `"min_interval_seconds": 8.0` 유지 및 개인 키 사용 |
| `No route to host` (`team_gpu`) | macOS 로컬 네트워크 권한 미허용 또는 서버 포트/방화벽 | macOS `설정 → 개인정보 보호 및 보안 → 로컬 네트워크` 허용 및 서버 `11434/tcp` 확인 |
| `quality_gate` Hard-Fail (`0 passed` / `skipped` / `tampered`) | 테스트 0건 통과, `pytest.skip()` 주입, 또는 테스트 파일 수정 시도 | 워커가 테스트를 건드리지 않았는지 확인하고 테스트·명세를 명확히 보완 후 재시도 |
| `agy` MCP `3m0s` 타임아웃 (4개+ 대형 배치) | MCP 클라이언트 기본 하드 타임아웃(180s)이 먼저 발동 | **`nim_worker.py tdd-batch --tasks-file tasks.json --batch-timeout 360`** Skill CLI 경로로 실행 *(파일은 `{"tasks":[...]}`가 아닌 **JSON 배열 `[...]`** 형식)* |
| Groq `HTTP 429` (`OTPM Limit 1000`) / 코드 절단 | `qwen3.8-27b` 분당 출력 토큰(`OTPM`) 1,000 제한 / `gpt-oss-20b`의 `max_tokens_cap=2048` 추론 토큰 소진 | `qwen3.8-27b`는 1,000 출력 토큰 이내 소형 모듈 한정, `gpt-oss-*`는 더 큰 `max_tokens_cap` 또는 비추론 모델/로컬 GPU 사용 |

---

## 6. 실측 사례 연구: 언제 위임하고, 언제 단독 처리하며, 보안 한계는 어디인가?

> 전체 실측 수치·원인 분석·보안 경계 정본: [BOARD_AB_AND_PRIVACY_REALITY.md](./BOARD_AB_AND_PRIVACY_REALITY.md)

### 6.1 비용 역전 사례 연구 (`case-06-batch-ab` vs `case-07-board-ab`)

| 실험 ID | 작업 구조 | 호출 방식 | 가중 비용 변화 | 소요 시간 | 교훈 |
|---|---|---|---:|---:|---|
| **`case-06-batch-ab`** | 독립 모듈 3개 + 분리 테스트 | `nim_tdd_batch` | **`-31.68%` 절감** | `70.19s` vs `23.32s` | 배치·실패 로그 격리 시 유효 |
| **`case-07-board-ab`** | 강결합 웹앱 5파일 + 단일 공유 테스트 (`gemini-helium-medium`) | `nim_ask` 4회 순차 | **`+13.04% ~ +24.10%` 역전** | **`403.74s`** vs `40.72s` | 강결합 중소형 앱은 단독 실행이 유리 |
| **`case-08-rag-toolkit-ab`** | 독립 4모듈(932~1,117줄) + 분리 테스트 (`gemini-helium-medium`) | **Skill CLI `tdd-batch`** (`nim`, `non-reasoning`) | **`-57.45% ~ -61.30%` 절감 (`Go`)** | **`164.00s`** vs `86.10s` | 대형 독립 배치는 MCP 3분 타임아웃 회피용 CLI 실행이 최강 ([상세](./RAG_TOOLKIT_AB_REPORT.md)) |

### 6.2 위임 판정 체크리스트 (실습 시작 전 1분 점검)

| 점검 항목 | `Frontier Solo` (단독 처리) | `nim_tdd_batch` (배치 위임) | `Air-gapped / Local-only Agent` |
|---|---|---|---|
| **1. 결합도 (`coupling`)** | 파일 간 강결합·단일 공유 테스트 | **독립 파일 2–4개 + 분리 테스트** | 기밀·규정 준수 프로젝트 |
| **2. 규모 (`scale`)** | 150줄 미만 단일 수정 또는 중소형 통합 앱 | **단일 150줄+ / 배치 총 150줄+ / 10KB+ 컨텍스트** | 전체 실행·추론 평면 격리 필수 |
| **3. TTL 예산 (`ttl_budget`)** | 예상 소요 300초 초과 위험(캐시 만료) | **`<= 180s`** (5분 프롬프트 캐시 TTL 안전 마진) | 외부 캐시 TTL 해당 없음 |
| **4. 민감도 (`sensitivity`)** | 일반/교육용 공개 코드 | 일반/교육용(`local`/`team_gpu`는 워커 트래픽만 0바이트) | **전체 워크플로우 비노출 필요** |

- **실패/타임아웃 에스컬레이션 규칙**: `nim_tdd_batch` 실행 중 `HTTP 413`/`429` 또는 `180s` 타임아웃이 발생하면 무한 재시도하지 말고 **즉시 `Frontier Solo`로 전환하거나 태스크를 더 작게 분할**하세요.

### 6.3 수업 토론 포인트: “로컬 워커면 프론티어는 코드를 절대 못 보는가?”

1. **정답은 “아니요”입니다.** 프론티어 에이전트(`agy`)는 동일 워크스페이스 읽기 권한을 보유하며, 테스트·명세·심볼 계약을 직접 작성·열람합니다.
2. **토론 질문**: *“우리 팀 프로젝트의 독점 API 시그니처와 비즈니스 규칙이 테스트 코드에 적혀 있다면, `team_gpu` 프로필만으로 충분할까요? 아니면 실행·추론 평면을 모두 분리한 `Air-gapped / Local-only Agent` 또는 엔터프라이즈 ZDR/VPC 환경이 필요할까요?”*
