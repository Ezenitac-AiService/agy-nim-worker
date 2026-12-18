# Implementation Plan: 프로젝트 초기화 자동화 스크립트 (`scripts/init-project.sh`)

**Branch**: `002-init-project-script` | **Date**: 2026-12-18 | **Spec**: [spec.md](./spec.md)

**Note**: Grounded in direct inspection of `/Users/dev/DEV/agy-nim-worker` (`templates/`, `.agents/skills/nim-worker/`, `src/nim_worker/security.py`, `.venv/bin/python`).

## Summary

새 프로젝트에 단독 `nim-worker`의 템플릿(`GEMINI.md.template`, `constitution-tdd.md.template`, `pre-commit.template`), Skill(`.agents/skills/nim-worker/`), Git `pre-commit` 훅, `.gitignore`/`.git/info/exclude` 멱등 마커 블록, Spec Kit 초기화를 원커맨드로 안전하게 적용하는 `scripts/init-project.sh`와 보조 Python 헬퍼(`scripts/init_helper.py`)를 구현한다. 기존 파일은 절대 덮어쓰지 않고 `.nim-worker-init/*.proposed` 및 `MERGE_GUIDE.md`로 안내하며, Unit -> Integration -> E2E(신규 프로젝트 Spec Kit + MCP `nim_tdd_green` 오프라인 연동) -> Acceptance 4계층 테스트로 검증한다.

## Technical Context

**Language/Version**: POSIX `bash` (`set -Eeuo pipefail`) + Python `3.12.13` (`scripts/init_helper.py`, `.venv/bin/python` 우선, 부재 시 `python3` + `PYTHONPATH` 폴백).
**Primary Dependencies**: `nim_worker.security` (`ALLOWED_RUNNERS`, `validate_test_command`), `git`, `specify` (`1.5.1`, 선택적), `agy` (`1.5.32`, 선택적).
**Storage**: Target project filesystem + `.nim-worker-init/` staging directory (no global `~/.gemini/config/mcp_config.json` or `~/.config/nim-worker/api_key` writes).
**Testing**: `pytest 9.2.0` (`.venv/bin/pytest`) across `tests/unit/`, `tests/integration/`, `tests/e2e/` (`bats` and `shellcheck` are not installed in this environment).
**Target Platform**: macOS / POSIX environments.
**Project Type**: CLI initialization script + Python helper + multi-layer test suite.
**Performance Goals**: Offline initialization and smoke check complete in < 5 seconds with zero external API calls unless `--live-smoke` is explicitly passed.
**Constraints**: Before explicit user approval, NEVER modify any project outside `/Users/dev/DEV/agy-nim-worker` (tests use `tmp_path` only) and NEVER modify global `~/.gemini/config/mcp_config.json` or `~/.config/nim-worker/api_key`.

## Constitution Check

| Principle | Gate Requirement | Status | Verification Strategy |
|---|---|---|---|
| **I. TDD 필수** | `[TEST]` Red 확인 후 `[IMPL]` 진행 | PASS | Unit/Integration/E2E/Acceptance 테스트 선작성 및 Red 확인 후 구현 |
| **II. 오프라인 모의 검증 우선** | API 키·외부 네트워크 없이 전체 테스트 통과 | PASS | `tmp_path` + stubbed `PATH` (`agy`, `specify`) + `MockNimServer` |
| **III. 실측 기반 설계** | 실제 경로·화이트리스트·도구 실측 반영 | PASS | `templates/*.template`, `ALLOWED_RUNNERS`, `nim_worker.py` CLI 실측 완료 |
| **IV. 비파괴·승인 원칙** | 승인 전 외부 프로젝트·전역 설정 무수정 | PASS | 테스트는 `tmp_path` 전용, `--live-smoke`는 기본 비활성 |
| **V. API 키·비밀 보호** | 키 값 읽기/출력/로그 금지, `0600` 권한만 점검 | PASS | `stat` 권한 검사만 수행, 가짜 `0644`/`0600` 키 무노출 테스트 |
| **VI. 외부 전송 최소화 및 실행 보안** | 위험 경로 거부, 리터럴 치환, 화이트리스트 점검 | PASS | `realpath` 가드, `str.replace` 리터럴 치환, `ALLOWED_RUNNERS` 대조 |
| **VIII. 무손실·멱등 초기화** | 기존 파일 보존, `.nim-worker-init/*.proposed`, 2회 멱등 | PASS | 바이트 보존·`MERGE_GUIDE.md`·마커 블록·2회 연속 실행 검증 |

## Project Structure

### Documentation (this feature)

```text
specs/002-init-project-script/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── cli-and-exit-codes.md
└── tasks.md
```

### Source & Test Layout (repository root)

```text
scripts/
├── init-project.sh              # Main bash entrypoint (CLI parsing, TTY prompts, git/speckit/skill/smoke orchestration)
└── init_helper.py               # Python helper (realpath guard, literal substitution, diff/MERGE_GUIDE, marker append, ALLOWED_RUNNERS check)

tests/
├── unit/
│   └── test_init_helper.py      # Unit: path safety, literal substitution, whitelist warning, marker idempotency, unified_diff
├── integration/
│   └── test_init_project.py     # Integration: --dry-run, copy/symlink/skip, core.hooksPath, --local-only, 0644 key masking, stub agy/specify
└── e2e/
    └── test_new_project_mcp_flow.py  # E2E & Acceptance: init-project.sh -> new project Spec Kit + TDD Red -> MCP nim_tdd_green (MockNimServer) -> Green + pre-commit
```

## Complexity Tracking

> No Constitution Check violations; table intentionally empty.
