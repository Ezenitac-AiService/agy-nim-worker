# 훈련생 5분 실습 치트시트 (`CLASSROOM_QUICKSTART`)

> **대상**: GPU 제약 환경(예: GTX 960 2GB)의 20명 정원 ML/DL/LLM/RAG 과정 훈련생  
> **목표**: ① 무료 클라우드(`nim` 또는 `groq`)로 SDD+TDD 오케스트레이터-워커 실습 → ② 팀 공유 LAN GPU 서버(`team_gpu`, RTX 3060 12GB 등)로 **워커 생성 트래픽 0바이트(프론티어·테스트·명세는 별도)** 실무 전환

---

## Step 1. 워커 설치 및 오프라인 자가 점검 (1분)

```bash
git clone https://github.com/Ezenitac-AiService/agy-nim-worker.git
cd agy-nim-worker
uv venv --python 3.12 .venv
uv pip install -e ".[dev]" --python .venv/bin/python
.venv/bin/pytest -q   # API 키 없이 110 tests 전체 통과 확인
```

---

## Step 2. 개인 API 키 안전 저장 (`0600`, 채팅창·Git 절대 입력 금지)

> **주의**: Groq 무료 티어(`8,000 TPM`)와 NVIDIA NIM(`40 RPM`)은 계정 단위 한도이므로 **반드시 훈련생 개인 계정 키**를 발급해 사용하세요.

### macOS (`zsh`)

```zsh
mkdir -p ~/.config/nim-worker && chmod 700 ~/.config/nim-worker

# (택 1) NVIDIA NIM 키 저장
read -rs "K?NVIDIA API Key: " && printf '%s\n' "$K" > ~/.config/nim-worker/api_key && unset K && chmod 600 ~/.config/nim-worker/api_key && echo "\nSaved NIM key"

# (택 2) Groq 키 저장 (선택)
read -rs "K?Groq API Key: " && printf '%s\n' "$K" > ~/.config/nim-worker/groq_api_key && unset K && chmod 600 ~/.config/nim-worker/groq_api_key && echo "\nSaved Groq key"
```

### Linux / WSL (`bash`)

```bash
mkdir -p ~/.config/nim-worker && chmod 700 ~/.config/nim-worker
read -rs -p "NVIDIA API Key: " K && printf '%s\n' "$K" > ~/.config/nim-worker/api_key && unset K && chmod 600 ~/.config/nim-worker/api_key && echo
```

---

## Step 3. 3종 프로필 설정 (`~/.config/nim-worker/config.json`)

아래 템플릿을 `~/.config/nim-worker/config.json`에 저장하면 `nim` ↔ `groq` ↔ `team_gpu`(사내 LAN)를 프로필 이름 하나로 전환할 수 있습니다. *(팀 GPU 서버 IP는 강사가 안내한 팀 서버 주소로 변경)*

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

- **MCP 등록 (최초 1회)**:

  ```bash
  .venv/bin/python -m nim_worker.mcp_register --python-exe "$(pwd)/.venv/bin/python"
  agy mcp list
  ```

- **최초 연결 확인 (세션마다 반복 호출 금지, 최초 1회·장애 시만)**:

  ```bash
  .venv/bin/python .agents/skills/nim-worker/scripts/nim_worker.py status --profile nim
  .venv/bin/python .agents/skills/nim-worker/scripts/nim_worker.py status --profile team_gpu
  ```

---

## Step 4. 새 실습 프로젝트 원커맨드 초기화 (1분)

```bash
./scripts/init-project.sh /path/to/my-lab-project \
  --init-git \
  --test-cmd "pytest -q" \
  --non-interactive
```

- 기존 `GEMINI.md`·`constitution.md`·`pre-commit` 훅은 덮어쓰지 않고 보존되며, 충돌 시 `.nim-worker-init/MERGE_GUIDE.md`가 생성됩니다.

---

## Step 5. 실전 TDD 배치 위임 & 반드시 피할 3가지 안티패턴

### 권장 실행 패턴

1. **프론티어(`agy`)**: 스펙 작성 → 실패 테스트(`[TEST]`) 작성
2. **워커(`nim_tdd_batch`)**: 2–4개 GREEN 태스크를 **1회 배치 호출** (`batch_timeout_seconds=180.0`)
   - 팀 LAN `gemma4` 사용 시 **`reasoning_effort="none"`** 지정 (10배 가속, **워커 생성 트래픽 0바이트(프론티어·테스트·명세는 별도)**)
   - Groq 사용 시 셸에서 `export GROQ_API_KEY="$(cat ~/.config/nim-worker/groq_api_key)"` 후 `profile="groq"`
3. **프론티어 수용**: `<=1KB` `quality_gate` 요약(`diff_stat`, `public_symbols`, `warning_count`)만 확인하고 **통과 파일 `read_file` 금지**

### 반드시 피할 3가지 안티패턴 (실측 검증됨)

| 안티패턴 | 실제 손실 | 올바른 대응 |
|---|---|---|
| 성공한 워커 코드를 프론티어가 `read_file`로 다시 읽기 | 소형 `-59.8%` 손실 | `quality_gate` 요약만 보고 기능 체크포인트에서만 리뷰 |
| 배치가 5분(300s) 초과해 프론티어 캐시 TTL 만료 | 120k 맥락 `-107.9%` 역전 | 배치 2–4개, 기본 `180s` 타임아웃 준수 |
| 150줄 미만 단순 수정·복잡 디버깅을 워커에 위임 | 3회 실패 시 `-45% ~ -93%` 손실 | 150줄 미만 수정·설계·디버깅은 프론티어 단독 처리 |

---

## 참고 문서

- [전체 프로젝트 최종 결과 보고서](./FINAL_PROJECT_REPORT.md)
- [배치 효율 · 100k+ 캐시 TTL · 3종 백엔드 실측 리포트](../specs/007-worker-token-efficiency/efficiency-benchmark-report.md)
