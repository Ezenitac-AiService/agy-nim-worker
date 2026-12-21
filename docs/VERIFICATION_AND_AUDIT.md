# 프로젝트 검토·검증·분석 종합 보고서 (`VERIFICATION_AND_AUDIT`)

본 문서는 `agy-nim-worker` 구축(`001`–`005`) 전 과정에서 수행한 오프라인 자동 테스트, 실전 파일럿 워크플로우 감사, 33종 모델 1차 스크리닝 및 Top 5 심층 벤치마크 결과를 종합합니다.

---

## 1. 오프라인 4계층 자동 테스트 피라미드

모든 기능은 실제 `NVIDIA_API_KEY`나 외부 네트워크 없이 `MockNimServer`(`ThreadingHTTPServer`)와 `tmp_path` 기반 오프라인 테스트로 검증되었습니다.

| 계층 | 테스트 파일 | 검증 범위 |
|---|---|---|
| **Unit** | `test_config.py`, `test_credentials.py`, `test_security.py`, `test_throttle.py`, `test_client.py`, `test_usage_log.py`, `test_mcp_register.py`, `test_init_helper.py`, `test_audit_quality.py`, `test_release_docs.py` | 설정·`0600` 키 거부·마스킹·경로/민감파일/명령 화이트리스트·`flock` 슬롯 예약·429/400 2단계 폴백·JSONL 로그·`mcp_config.json` 병합·리터럴 치환·AST 품질 판정·공개 문서 링크/위생 |
| **Integration** | `test_core_status.py`, `test_core_ask.py`, `test_core_tdd_green.py`, `test_concurrency.py`, `test_templates_and_hook.py`, `test_init_project.py` | `status`/`ask`/`tdd-green`, `context_files`/`max_tokens`, 다중 프로세스 동시성, `pre-commit` 차단, `init-project.sh` 무손실·멱등·`core.hooksPath`·`--local-only` |
| **Contract** | `test_mcp_skill_parity.py` | MCP 도구와 Skill CLI 간 동일 JSON 스키마·보안 차단·`usage.jsonl` 형식·stdio JSON-RPC `stdout` 무오염 |
| **E2E / Acceptance** | `test_new_project_mcp_flow.py` | 신규 프로젝트 `init-project.sh` 초기화 → 실패 테스트(Red) → `pre-commit` 차단 → MCP `nim_tdd_green` 구현(Green) → 커밋 통과 |

---

## 2. 실전 파일럿 워크플로우 감사 결과 (`003-live-workflow-audit`)

실제 Spec Kit 프로젝트 수명주기 및 6가지 예외 시나리오를 파일럿 환경에서 검증해 다음 이슈를 발견하고 핵심 2건(`HIGH`)을 즉시 수정·회귀 테스트했습니다.

| ID | 심각도 | 발견 내용 | 조치 상태 |
|---|---|---|---|
| `AUD-001` | **HIGH** | `init-project.sh`가 `git init` 후 `specify init --here --integration agy`를 비대화형 플래그 없이 호출해 입력 대기(Hang) 발생 | **수정 완료** (`--force --script py --ignore-agent-tools </dev/null` 적용 + 회귀 테스트) |
| `AUD-002` | **HIGH** | `tests/` 하위 테스트가 루트 모듈을 import할 때 `pytest` 단독 실행 시 `ModuleNotFoundError` 발생 | **수정 완료** (`core.py` `_run_test_command`에 `PYTHONPATH` `repo_root` prepend + 회귀 테스트) |
| `AUD-003` | MEDIUM | `nim_tdd_green`은 단일 `target_file`만 수정 가능(다중 파일 동시 리팩토링 불가) | 설계 경계로 문서화 (프론티어가 파일 단위로 순차 분할 호출) |
| `AUD-004` | MEDIUM | 모순된 테스트 조건에서 모델이 내부 상태 카운터로 **Test Gaming** 시도 가능 | 프론티어 `[TEST]` 순수성 검증 및 `git diff` 리뷰 필수 유지 |

---

## 3. 다중 모델 스크리닝 및 Top 5 심층 벤치마크 (`004-deep-model-eval`)

### 3.1 Stage 1 순차 스크리닝 (`GET /v1/models` 33종)

- 비채팅 모델 14종 + 기탈락 1종(`nvidia/nemotron-3-ultra-550b-a55b`) 제외 후 18종을 `2.5초` 간격·`30초` 타임아웃으로 순차 테스트.
- **1회 통과(`pass@1`) 8종**, 2회 통과 2종, HTTP 404 미제공 6종, 타임아웃 2종 확인.
- 기존 앵커 2종 + 신규 최상위 3종으로 **Top 5** 선정: `qwen/qwen4-35b-a3b`, `z-ai/glm-5.3-flash`, `nvidia/nemotron-3.5-bolt-e4b`, `poolside/laguna-xs-2.1`, `thinkingmachines/inkling-2-mini`.

### 3.2 Stage 2 심층 평가 (기본 · 긴 코드 · 대용량 컨텍스트 · 추론 vs 비추론)

| 모델 | 추론 모드 (`pass@1` / 긴 코드 / 대용량 컨텍스트) | 비추론 모드 (`pass@1` / 긴 코드 / 대용량 컨텍스트) | 최종 판정 |
|---|---|---|---|
| **`qwen/qwen4-35b-a3b`** | **3/3 `pass@1`** (`25.8s` 394줄 `q=100` / `4.3s` `q=100`) | **3/3 `pass@1`** (`18.5s` 277줄 `q=100` / **`1.6s`** `q=80`) | **주력 (Primary & Large-Context)** |
| **`thinkingmachines/inkling-2-mini`** | 2/3 `pass@1` (긴 코드 `iter=2`, `18.2s`, `q=100`) | **3/3 `pass@1`** (**`9.5s`** 194줄 `q=100` / `5.1s` `q=80`) | **고속 긴 코드 특화 (`non-reasoning` 전용)** |
| **`z-ai/glm-5.3-flash`** | **3/3 `pass@1`** (`12.7s` 164줄 `q=100`, 최소 토큰 / `4.1s` `q=100`) | 2/3 (`4096` 긴 코드 **빈 응답 `lines=0`** 실패, `8192` `177.8s`) | **추론 모드 전용 보조 (`reasoning` 전용)** |
| `nvidia/nemotron-3.5-bolt-e4b` | 2/3 `pass@1` (긴 코드 `iter=2`, `68.7s`) | 2/3 `pass@1` (긴 코드 `iter=2`, `35.4s`) | 예비 폴백 |
| `poolside/laguna-xs-2.1` | 긴 코드 `4096`/`8192` 모두 3회 실패 (`F`) | 긴 코드 `4096`/`8192` 모두 3회 실패 (`F`) | **탈락 (Excluded)** |

---

## 4. 알려진 한계점 및 향후 과제

1. **단일 `target_file` 범위**: `nim_tdd_green`은 한 번에 1개 파일만 안전하게 수정합니다. 다중 파일 변경이 필요한 기능은 프론티어(`agy`)가 태스크를 파일 단위로 분리해 순차 호출해야 합니다.
2. **추론 모델 `max_tokens` 고갈**: 일부 모델(`glm-5.3-flash` 비추론 등)은 `max_tokens=4096`에서 내부 추론 토큰 소진으로 빈 `content`가 발생할 수 있으므로, 긴 모듈 생성 시 `max_tokens=8192` 옵션 또는 검증된 모드(`qwen4` / `inkling-2-mini` 비추론 / `glm-5.3-flash` 추론)를 사용해야 합니다.
3. **40 RPM 공유 티어 한계**: 무료/개발 티어 한도를 보호하기 위해 `throttle.lock` 기본 `2.0초` 간격이 적용되므로 대량 병렬 호출에는 적합하지 않습니다.

> 상세 원시 감사 기록은 [specs/003-live-workflow-audit/audit-report.md](../specs/003-live-workflow-audit/audit-report.md) 및 [specs/004-deep-model-eval/deep-eval-report.md](../specs/004-deep-model-eval/deep-eval-report.md)에서 확인할 수 있습니다.
