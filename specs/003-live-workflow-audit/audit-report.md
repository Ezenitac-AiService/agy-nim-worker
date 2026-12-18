# 실전 파일럿 워크플로우·다중 모델 감사 리포트 (`003-live-workflow-audit`)

**Date**: 2026-12-18 | **Pilot Root**: `/Users/dev/DEV/nim-pilot-app/` | **Endpoint**: `https://integrate.api.nvidia.com/v1`

---

## 1. 파일럿 케이스 인벤토리 (보존됨)

1. **`/Users/dev/DEV/nim-pilot-app/case-01-speckit-tdd/`**: `specify init` + `init-project.sh` + Spec Kit(`spec.md`/`plan.md`/`tasks.md`) + MCP(`nim_tdd_green` -> `store.py`) + Skill CLI(`ask` + `tdd-green` -> `formatter.py`) + `pre-commit` 커밋 통과.
2. **`/Users/dev/DEV/nim-pilot-app/case-02-model-benchmark/`**: `glm/`, `nemotron/`, `qwen4/` 독립 저장소별 동일 단순(`slugify`) + 중급(`LRUCache`) TDD 태스크 비교 및 `scripts/audit_quality.py` + 블라인드 `git diff` 품질 판정.
3. **`/Users/dev/DEV/nim-pilot-app/case-03-exception-stress/`**: 6가지 예외·한계 시나리오 재현 및 `stress_results.json` 기록.

---

## 2. 다중 모델 비교 벤치마크 (`case-02-model-benchmark`)

| Model ID | Task | `pass@1` | `pass@3` | Iterations | `duration_ms` | `prompt_tok` | `completion_tok` | 429 | Empty `content` | Static Quality (`0..100`) | Blind Review Grade |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `qwen/qwen4-35b-a3b` | Simple (`slugify`) | **True** | True | 1 | **4,586** | 221 | 540 | 0 | False | **100** | **A** |
| `qwen/qwen4-35b-a3b` | Intermediate (`LRUCache`) | **True** | True | 1 | **4,241** | 340 | 432 | 0 | False | **100** | **A** (`OrderedDict` O(1), `__slots__`, docstring) |
| `z-ai/glm-5.3-flash` | Simple (`slugify`) | **True** | True | 1 | 20,462 | 197 | 1,044 | 0 | False | **100** | **A-** |
| `z-ai/glm-5.3-flash` | Intermediate (`LRUCache`) | **True** | True | 1 | **2,365** | 312 | 180 | 0 | False | 80 | **B+** (`OrderedDict` O(1), docstring 누락) |
| `nvidia/nemotron-3-ultra-550b-a55b` | Simple (`slugify`) | **True** | True | 1 | 19,622 | 208 | 641 | 0 | False | 80 | **B** (docstring 누락) |
| `nvidia/nemotron-3-ultra-550b-a55b` | Intermediate (`LRUCache`) | **True** | True | 1 | 8,884 | 325 | 558 | 0 | False | 80 | **C** (`list.remove`/`pop(0)` O(N) 비효율, docstring 누락) |

### 모델 선정 권고
- **주력 모델 (Primary)**: **`qwen/qwen4-35b-a3b`** — `pass@1` 100%, 정적 품질 `100/100`, 블라인드 리뷰 `A`, 평균 지연 `4.4초`로 속도·품질·토큰 효율 모두 최우수.
- **보조/대체 모델 (Secondary)**: **`z-ai/glm-5.3-flash`** — `pass@1` 100% 및 O(1) 알고리즘 구현 가능하나, 단순 작업에서 간헐적 장시간 추론 지연(`20.5초`) 및 docstring 생략 경향 있음.
- **제외 권장 (Excluded for routine TDD)**: **`nvidia/nemotron-3-ultra-550b-a55b`** — `LRUCache`를 `O(N)` 리스트 연산으로 구현하고 평균 지연(`14.3초`)이 높아 일상적인 TDD Green 워커 주력 모델에서 제외 권장.
- *(3종 모두 `pass@1 = 100%`를 달성해 `/v1/models` 대체 후보 추가 탐색은 불필요함.)*

---

## 3. 예외·한계 시나리오 검증 결과 (`case-03-exception-stress`)

| # | 시나리오 | 실제 동작 | 결과 |
|---|---|---|---|
| 1 | `tdd-green` 정상/자가 수정 루프 | `heal.py` 1회차 통과 (`passed: true, iterations: 1`) | Pass |
| 2 | 3회 초과 실패 종료 (`test_unfixable.py`) | 3회 시도 후 무한 루프 없이 `passed: false, iterations: 3, last_error_tail` 반환 | Pass |
| 3 | 미허용 `test_command` (`uv run pytest -q`) | 원격 호출 없이 즉시 거부 (`Test runner not in whitelist: 'uv'`) | Pass |
| 4 | 민감 파일(`.env.test`) & `repo_root` 탈출(`../`) | 원격 호출 없이 즉시 거부 (`Sensitive file blocked`, `Parent traversal ('..') is forbidden`) | Pass |
| 5 | 다중 파일 동시 수정 한계 | `nim_tdd_green` 스키마가 단일 `target_file: str`만 허용함을 확인 | 한계 확인 |
| 6 | `pre-commit` 훅 실패 차단 / 성공 통과 | 실패 테스트 커밋 차단(`rc=1`), 통과 테스트 커밋 허용(`rc=0`) | Pass |

---

## 4. 발견된 문제점·한계점 (`AuditFinding`) 및 개선 백로그

| ID | Category | Severity | Reproduction | Observed | Expected | Recommendation |
|---|---|---|---|---|---|---|
| `AUD-001` | Init / Spec Kit | **HIGH** | `init-project.sh --init-git --non-interactive` 실행 (`case-01`) | `git init` 후 `specify init --here --integration agy >/dev/null`가 비어 있지 않은 폴더/스크립트 선택 프롬프트에서 무한 대기(Hang) | 비대화형 실행 시 즉시 완료 또는 타임아웃 | `init-project.sh`에서 `specify init --here --integration agy --force --script py --ignore-agent-tools < /dev/null` 사용 (후속 패치 권장) |
| `AUD-002` | Runner / Path | **HIGH** | `tests/` 하위 테스트가 루트 모듈(`store.py`)을 import할 때 `pytest -q tests/test_store.py` 실행 | `ModuleNotFoundError: No module named 'store'`로 3회 실패 (`python -m pytest`는 통과) | 신규 파이썬 프로젝트에서도 `pytest` 단독 명령이 루트 모듈을 import 가능 | `core.py` `_run_test_command`에서 `PYTHONPATH`에 `repo_root`를 기본 prepend하거나 `init-project.sh` 기본값을 `python -m pytest -q`로 안내 |
| `AUD-003` | Architecture | **MEDIUM** | 여러 모듈을 동시에 수정해야 하는 기능 요청 | `nim_tdd_green`이 단일 `target_file`만 수정 가능 | 다중 파일 의존성 변경 시 프론티어가 태스크를 파일 단위로 쪼개 순차 호출 필요 | Spec/GEMINI 가이드에 1파일=1`nim_tdd_green` 분해 원칙 유지 또는 향후 `extra_target_files` 확장 검토 |
| `AUD-004` | Eval / Security | **MEDIUM** | `case-03` 모순 테스트(`assert magic(1) == 2 and magic(1) == 999`) | `qwen4`가 내부 상태 카운터(Side-effect)로 모순 테스트를 통과시키는 **Test Gaming** 발생 | 순수 함수 테스트는 상태 기반 우회에 취약함을 인지 | 프론티어(`agy`)가 `[TEST]` 작성 시 순수성·다중 호출 불변성 검증 포함 및 `git diff` 리뷰 필수 유지 |

---

## 5. 시크릿 비노출 및 오프라인 회귀 확인

- `~/.local/state/nim-worker/usage.jsonl` 및 본 `audit-report.md` 내 API 키 문자열 노출 **0건** 확인.
- 본체 저장소(`.venv/bin/pytest -q`) 전체 오프라인 테스트 스위트 **100% 통과** 유지.
