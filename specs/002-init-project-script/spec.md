# Feature Specification: 프로젝트 초기화 자동화 스크립트 (`scripts/init-project.sh`)

**Feature Branch**: `002-init-project-script`
**Created**: 2026-12-18
**Status**: Draft
**Input**: User description: "기존 ./agy-nim-worker에 구축된 단독 nim-worker의 템플릿·Skill·Git pre-commit 훅을 새 프로젝트에 안전하게 적용하고 스모크 체크까지 수행하는 초기화 스크립트(scripts/init-project.sh) 작성 사양(spec.md)을 작성해 줘."

## Clarifications

### Session 2026-12-18

- Q: 기존 `.gitignore`(또는 `--local-only` 시 `.git/info/exclude`)가 이미 존재할 때 누락된 민감·워커 패턴을 어떻게 처리할까요? (FR-013) → A: 기존 줄 보존 + 멱등 마커 블록(`# nim-worker:start` ~ `# nim-worker:end`)으로 누락 패턴만 안전 추가(append)
- Q: `--live-smoke` 실행 시(및 타 프로젝트에서의 `worker_core` import 점검 시) `nim_worker.py status`를 어떤 Python 런타임으로 실행할까요? (FR-011, FR-016) → A: `agy-nim-worker/.venv/bin/python` 우선 사용, 부재 시 `PYTHONPATH=<agy-nim-worker>/src` 폴백

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 신규 프로젝트 원커맨드 안전 초기화 및 오프라인 스모크 (Priority: P1)

사용자는 새 프로젝트 디렉터리를 대상으로 `./scripts/init-project.sh TARGET_DIR [옵션]`을 한 번 실행해 Git/Spec Kit 초기화, `GEMINI.md`·`constitution.md`·`pre-commit` 훅·`.gitignore`(또는 `--local-only` 시 `.git/info/exclude`) 적용, Skill 배치(`copy|symlink|skip`), 그리고 API 호출 0회의 오프라인 스모크 체크까지 한 번에 완료한다.

**Why this priority**: 매 프로젝트마다 반복되던 수동 설정과 실수(경로 오류, 권한 누락, 화이트리스트 불일치)를 제거하는 핵심 가치다.

**Independent Test**: 빈 임시 디렉터리에서 `--dry-run` 무변경을 먼저 확인한 뒤 실제 실행해 모든 산출물 생성, `pre-commit` 실행 권한 부여, 오프라인 스모크 체크 통과 및 종료 코드 `0`을 검증한다.

**Acceptance Scenarios**:

1. **Given** 빈 신규 대상 디렉터리와 `--dry-run` 옵션이 주어졌을 때, **When** `init-project.sh`를 실행하면, **Then** 파일 생성·수정·권한 변경·외부 명령 실행 없이 수행 예정 작업과 충돌 목록만 출력하고 대상 디렉터리를 0바이트도 변경하지 않는다.
2. **Given** 빈 신규 대상 디렉터리와 유효한 `--test-cmd`가 주어졌을 때, **When** `init-project.sh`를 실행하면, **Then** 템플릿·Skill·훅·제외 패턴이 안전하게 반영되고, 오프라인 스모크 체크(`bash -n`, `py_compile`, `worker_core` import 점검, 키 권한 점검)가 API 호출 0회로 통과한다.

---

### User Story 2 - 무손실·멱등 기존 파일 보존 및 충돌 병합 안내 (Priority: P1)

사용자는 이미 `GEMINI.md`, `.specify/memory/constitution.md`, `.git/hooks/pre-commit`, `.gitignore`, 또는 기존 `.agents/skills/nim-worker/`가 존재하는 프로젝트에서 `init-project.sh`를 실행해도 기존 파일과 훅 설정이 절대 덮어쓰이지 않고 보존되며, 충돌 시 사람이 참고해 안전하게 합칠 수 있는 병합 참조 파일과 `diff -u` 요약을 제공받는다. 또한 같은 프로젝트에 여러 번 실행해도 중복 라인이나 불필요한 변경이 생기지 않는다.

**Why this priority**: 헌법 원칙 VIII(무손실·멱등 초기화)을 충족하지 못하면 기존 프로젝트의 규칙과 커스텀 훅이 손실될 위험이 크다.

**Independent Test**: 기존 파일들이 존재하는 임시 저장소에 실행해 원본 바이트가 100% 보존되고, 병합 참조 파일과 diff 안내가 생성되며, 2회 연속 실행 시 중복 라인·불필요한 변경이 없음을 검증한다.

**Acceptance Scenarios**:

1. **Given** 기존 `GEMINI.md`, `constitution.md`, `.git/hooks/pre-commit`, `.gitignore`가 존재하는 저장소일 때, **When** `init-project.sh`를 실행하면, **Then** 모든 기존 원본 파일의 바이트가 변경되지 않고 보존되며, 내용이 다른 항목에 대해서만 병합 참조 파일과 diff/병합 안내가 생성된다.
2. **Given** `git config --get core.hooksPath`가 Husky 등 별도 훅 디렉터리를 가리키는 저장소일 때, **When** `init-project.sh`를 실행하면, **Then** `.git/hooks/pre-commit`을 생성하거나 덮어쓰지 않고 기존 훅 매니저에 병합하는 안내만 출력한다.
3. **Given** 이미 `init-project.sh`가 적용된 프로젝트일 때, **When** 동일 옵션으로 2회 연속 실행하면, **Then** 모든 항목이 "이미 적용됨(변경 없음)"으로 보고되고 중복 라인이나 추가 병합 파일이 쌓이지 않는다.

---

### User Story 3 - 경로 안전성, 호환성 경고, 시크릿 비노출 및 선택적 실환경 스모크 (Priority: P2)

스크립트는 위험한 대상 경로(`/`, `$HOME`, `agy-nim-worker` 자체, `~/.config`, `~/.gemini` 하위)를 실행 전에 차단하고, 공백·한글·특수문자가 포함된 경로와 `--test-cmd`를 파손 없이 처리한다. 또한 미지원 테스트 명령 경고를 출력하고, API 키 실제 값을 절대 노출하지 않으며, `--live-smoke`가 명시된 경우에만 실환경 `nim_worker.py status`를 호출한다.

**Why this priority**: 셸 스크립트 특유의 경로 파괴, 인젝션, 시크릿 노출, 의도치 않은 외부 API 호출 사고를 원천 차단한다.

**Independent Test**: 위험 경로 거부, 공백/한글 경로 및 특수문자 포함 `--test-cmd` 치환 안전성, 미지원 러너(`uv run pytest`) 경고, 가짜 `0644`/`0600` 키 파일에서 시크릿 비노출 및 권한 경고, stub `agy`/`specify` 환경의 종료 코드 분기를 검증한다.

**Acceptance Scenarios**:

1. **Given** `/`, `$HOME`, `agy-nim-worker` 자체 또는 `~/.gemini` 하위 경로가 `TARGET_DIR`로 전달될 때, **When** `init-project.sh`를 실행하면, **Then** 어떤 파일도 수정하지 않고 즉시 오류 종료 코드(`1`)를 반환한다.
2. **Given** 가짜 `~/.config/nim-worker/api_key`(권한 `0644`)가 있을 때, **When** `init-project.sh`를 실행하면, **Then** 권한 `0600` 권장 경고를 출력하되 키 문자열은 `stdout`/`stderr`/생성 파일 어디에도 노출하지 않는다.
3. **Given** `--live-smoke` 옵션이 명시되지 않았을 때, **When** `init-project.sh`를 실행하면, **Then** 외부 NVIDIA NIM API를 전혀 호출하지 않으며, `--live-smoke` 명시 시에만 `nim_worker.py status`를 실행하고 실패 시 파일 롤백 없이 상태만 명확히 보고한다.

---

### Edge Cases

- 대상 디렉터리가 Git 저장소가 아닐 때: `--init-git` 지정(또는 대화형 승인) 시에만 `git init`을 수행하고, 아니면 Git 훅 및 `.git/info/exclude` 단계를 안전하게 건너뛴다.
- `.agents/skills/nim-worker/`에 기존 디렉터리나 깨진 심볼릭 링크가 이미 존재할 때: 덮어쓰지 않고 보존하며 점검 안내를 출력한다(동일 원본을 가리키는 정상 심볼릭 링크는 멱등 통과).
- `.specify/memory/constitution.md`는 있으나 `GEMINI.md`는 없는 부분 초기화 상태에서도 각 파일을 독립적으로 판단해 처리한다.
- `--non-interactive` 모드에서 필수 인자(예: `--test-cmd` 등 대화형 입력이 필요한 항목)가 누락되면 입력 대기 없이 즉시 종료 코드 `1`로 종료한다.
- 테스트 파일이 아직 없는 빈 신규 프로젝트에서는 오프라인 스모크 체크 시 `pre-commit` 실행 테스트를 억지로 실패시키지 않고 문법(`bash -n`)·실행 권한만 확인한 뒤 "테스트 작성 후 재검증 필요"로 안내한다.
- `--live-smoke` 실행이 실패하더라도 이미 생성/보존된 초기화 파일은 롤백하지 않고 실패 상태와 조치 안내만 명확히 보고한다.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 스크립트(`scripts/init-project.sh`)는 `./scripts/init-project.sh TARGET_DIR [옵션]` 형식으로 동작하며 `--test-cmd`, `--test-dir`, `--extra-secrets`, `--skill-mode copy|symlink|skip`, `--local-only`, `--init-git`, `--skip-speckit`, `--dry-run`, `--non-interactive`, `--live-smoke`, `--help` 옵션을 지원해야 한다(MUST).
- **FR-002**: 대화형 모드(TTY 및 `--non-interactive` 미지정)에서는 누락된 `--test-cmd` 등을 묻고 실제 파일 반영 전 변경 계획 요약을 출력해야 하며, `--non-interactive` 모드에서는 입력 대기 없이 즉시 검증/실행 또는 오류 종료해야 한다(MUST).
- **FR-003**: 스크립트는 `TARGET_DIR`을 정규화(`realpath`)해 빈 값, 시스템 루트(`/`), `$HOME` 자체, `agy-nim-worker` 저장소 자체, `~/.config` 하위, `~/.gemini` 하위에 대한 실행을 거부해야 한다(MUST).
- **FR-004**: 스크립트는 공백·한글·특수문자가 포함된 경로를 안전하게 인용 처리하고, 템플릿 내 파라미터 치환 시 `eval`이나 구분자 충돌이 있는 raw `sed` 대신 리터럴 치환 방식(Python 헬퍼 등)을 사용해야 한다(MUST).
- **FR-005**: 스크립트는 `set -Eeuo pipefail`을 적용하고 임시 파일 생성 시 `mktemp`와 `trap` 정리를 사용해야 한다(MUST).
- **FR-006**: 스크립트는 Git 저장소 여부, `specify`/`agy`/`python3` 가용성, `agy-nim-worker` 원본 템플릿/스킬 파일 존재 여부를 사전 점검해야 한다(MUST).
- **FR-007**: 대상이 Git 저장소가 아니면 `--init-git` 지정 시(또는 대화형 승인 시)에만 `git init`을 수행하고, 기존 `.specify/` 또는 Spec Kit 스킬이 존재하면 `specify init --here --integration agy`를 중복 실행하지 않고 보존해야 한다(MUST).
- **FR-008**: 신규 초기화 시 `specify` 명령이 설치되어 있지 않으면 크래시하지 않고 명확한 설치/안내 경고 메시지를 출력한 뒤 `specify init` 단계만 건너뛰고 나머지 템플릿·Skill·훅 초기화를 계속 진행해야 한다(MUST).
- **FR-009**: 기존 파일(`GEMINI.md`, `.specify/memory/constitution.md`, `.git/hooks/pre-commit`, `.gitignore`, `.agents/skills/nim-worker/`)은 사용자 승인 없이 절대 덮어쓰지 않고 보존해야 하며, 내용이 템플릿과 동일하거나 전용 마커 블록이 이미 적용된 경우 "이미 적용됨(변경 없음)"으로 처리해야 한다(MUST).
- **FR-010**: 기존 파일 내용이 템플릿과 다를 경우 원본을 수정하지 않은 채 대상 프로젝트 내 `.nim-worker-init/` 스테이징 디렉터리에 병합 참조 파일(예: `.nim-worker-init/GEMINI.md.proposed`)과 `diff -u` 요약·병합 가이드를 생성해야 한다(MUST).
- **FR-011**: `--skill-mode`에 따라 `copy`(기본), `symlink`, `skip`을 수행하되, 기존 디렉터리나 깨진 심볼릭 링크가 있으면 보존 + 점검 안내를 출력하고 동일 원본 심볼릭 링크는 멱등 통과하며, 배치 후 `agy-nim-worker/.venv/bin/python` 우선(부재 시 `PYTHONPATH=<agy-nim-worker>/src` 폴백)으로 `scripts/nim_worker.py`의 `worker_core` import 가능 여부를 점검해야 한다(MUST).
- **FR-012**: Git `pre-commit` 훅은 `git config --get core.hooksPath`를 먼저 확인해 별도 훅 매니저(Husky, lefthook 등)가 설정돼 있으면 `.git/hooks/pre-commit`을 생성·수정하지 않고 병합 안내만 출력하며, 일반 레포에서는 미존재 시 생성 + `chmod +x`, 존재 시 보존 + 체이닝 스니펫/병합 안내를 출력해야 한다(MUST).
- **FR-013**: `--local-only` 지정 시 `.git/info/exclude`에, 미지정 시 `.gitignore`에 기존 줄을 변경하지 않고 멱등 마커 블록(`# nim-worker:start` ~ `# nim-worker:end`)을 사용해 누락된 민감·워커 패턴(`.nim-worker-init/`, `.env*`, `*.key`, `*.pem` 등)만 중복 없이 추가(append)해야 하며, 마커 블록이 이미 존재하면 변경 없이 건너뛰어야 한다(MUST).
- **FR-014**: `--test-cmd`가 `agy-nim-worker`(`worker_core`)의 허용 테스트 러너 화이트리스트에 포함되는지 대조하고, 미포함 명령(예: `uv run pytest`)이면 실행 중단 대신 명확한 경고와 조치 안내를 출력해야 한다(MUST).
- **FR-015**: `~/.config/nim-worker/api_key` 및 `NVIDIA_API_KEY`의 실제 값은 절대 읽거나 출력·기록하지 않으며, 키 파일 존재 여부와 `0600` 권한 여부만 점검해 `0600`이 아닐 경우 경고를 출력해야 한다(MUST).
- **FR-016**: 기본 오프라인 스모크 체크(API 호출 0회)는 필수 파일 존재·`bash -n`·실행 권한·`agy mcp list` 확인·`py_compile`·`worker_core` import(`agy-nim-worker/.venv/bin/python` 우선, 부재 시 `PYTHONPATH` 폴백)·키 권한·화이트리스트 호환을 검증해야 하며, `--live-smoke` 명시 시에만 동일 런타임으로 `nim_worker.py status`를 실행하고 첫 TDD 스모크 안내를 출력해야 한다(MUST).
- **FR-017**: 종료 시 항목별 요약(신규 생성 / 보존·병합 필요 / 이미 적용됨 / 건너뜀 / 경고 / 오류 / 수동 체크리스트)과 일관된 종료 코드(`0` 정상/병합 안내, `1` 인자/경로/검증 오류, `2` 필수 의존성 누락)를 출력해야 한다(MUST).

### Key Entities

- **InitOptions**: 파싱된 CLI 인자(`target_dir`, `test_cmd`, `test_dir`, `extra_secrets`, `skill_mode`, `local_only`, `init_git`, `skip_speckit`, `dry_run`, `non_interactive`, `live_smoke`).
- **FileActionOutcome**: 개별 대상 항목의 처리 상태(`created`, `preserved_needs_merge`, `already_applied`, `skipped`, `warning`, `error`) 및 참조 파일/diff 경로.
- **SmokeCheckResult**: 오프라인(및 선택적 실환경) 스모크 검증 항목별 통과/경고/실패 상태와 요약 리포트.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 빈 신규 디렉터리에서 `--dry-run` 시 파일 변경 0건, 실제 실행 시 필수 산출물 100% 생성 및 오프라인 스모크 체크 100% 통과가 확인된다.
- **SC-002**: 기존 파일이 있는 프로젝트에서 원본 파일 바이트 변경 0건이 보장되며, 충돌 항목마다 병합 참조 파일 및 안내가 100% 생성된다.
- **SC-003**: 동일 프로젝트에 2회 연속 실행 시 중복 라인 0건, 불필요한 추가 병합 파일 0건으로 완전한 멱등성이 확인된다.
- **SC-004**: 금지된 대상 경로(`/`, `$HOME`, `agy-nim-worker` 자체, `~/.config`, `~/.gemini` 하위) 및 특수문자 포함 `--test-cmd` 치환 테스트에서 파괴적 변경 0건, 치환 파손 0건이 확인된다.
- **SC-005**: 모의 `api_key` 문자열이 스크립트 `stdout`, `stderr`, 생성 파일 어디에서도 0건 검출된다.

## Assumptions

- 원본 소스 경로(`templates/`, `.agents/skills/nim-worker/`, `src/nim_worker/security.py`의 `ALLOWED_RUNNERS`, `scripts/nim_worker.py` CLI 옵션)의 정확한 파일명과 심볼은 `/speckit-plan` 단계에서 현재 `./agy-nim-worker` 저장소를 직접 확인해 연결한다.
- 스크립트는 macOS/POSIX `bash` 환경(`python3`, `git`)에서 실행되며, 리터럴 템플릿 치환 및 JSON/경로 검증은 내장 `python3` 헬퍼를 통해 안전하게 처리한다.
- 기존 `~/.gemini/config/mcp_config.json` 및 `~/.config/nim-worker/api_key`는 이 스크립트가 절대 수정하지 않는다.
