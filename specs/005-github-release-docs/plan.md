# Implementation Plan: GitHub 공개 저장소 패키징·문서화·릴리스 정비

**Branch**: `005-github-release-docs` | **Date**: 2026-12-18 | **Spec**: [spec.md](./spec.md)

## Summary

공개 GitHub 저장소(`Ezenitac-AiService/agy-nim-worker`)에 필요한 핵심 문서 4종(`README.md`, `LICENSE`, `docs/PROJECT_OVERVIEW.md`, `docs/VERIFICATION_AND_AUDIT.md`)을 작성하고, TDD 방식(`tests/unit/test_release_docs.py` 선행 Red → Green)으로 필수 섹션·상대 링크 유효성·개인 경로(`/Users/dev/`) 및 시크릿(`nvapi-`) 비노출을 자동 검증한다. 이어서 저장소 파일 정리 및 전체 회귀 검증 후 기존 `origin/main` 이력을 보존한 깔끔한 추가 커밋으로 푸시한다.

## Technical Context

**Language/Version**: Markdown + Python `3.12.13` (`pytest 9.2.0` for release-doc verification).
**Primary Dependencies**: None (Python stdlib `re`, `pathlib` in `tests/unit/test_release_docs.py`).
**Testing**: Offline TDD (`tests/unit/test_release_docs.py`) + full `.venv/bin/pytest -q` regression.
**Constraints**: Zero personal absolute paths (`/Users/dev/`) or API key strings in public docs; no force-push on `origin/main`.

## Constitution Check

| Principle | Gate Requirement | Status |
|---|---|---|
| **I. TDD 필수** | `tests/unit/test_release_docs.py` 선행 Red 확인 후 문서 작성 | PASS |
| **II. 오프라인 모의 검증 우선** | 전체 검증 오프라인 100% 통과 | PASS |
| **V. API 키·비밀 보호** | 공개 문서·저장소 시크릿 0건 검증 | PASS |

## Project Structure

```text
README.md                                # Public repo entrypoint
LICENSE                                  # MIT License (2026 Ezenitac-AiService) + educational/AS-IS/no-maintenance notice
docs/
├── PROJECT_OVERVIEW.md                  # Architecture, modules, MCP/Skill contracts, init-project.sh, security boundaries
└── VERIFICATION_AND_AUDIT.md            # Test pyramid, AUD-001..004, Stage 1/2 Top 5 benchmark, limitations & backlog
tests/unit/
└── test_release_docs.py                 # Automated check: required files, sections, relative links, zero personal paths/secrets
```

## Complexity Tracking

> No Constitution Check violations; table intentionally empty.
