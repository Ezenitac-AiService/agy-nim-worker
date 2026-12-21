# Implementation Plan: GitHub 공식 가이드·Standard Readme 기반 `README.md` 개편 및 GFM·여백 정규화

**Branch**: `012-readme-modernization` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

## Summary

`README.md`를 GitHub 공식 문서 및 Standard Readme 규격(5개 `style=flat` 클릭 뱃지, 목차, 8단계 감소 긴급도 순서, `Security` 전진 배치, `<details>` 트리 접기)으로 개편하고, `README.md` + `docs/` 전체(7개 문서)의 **GFM 한국어 `**` 강조 깨짐(10건)**과 **블록 여백(`MD022`/`MD031`/`MD032`/`MD058`)**을 교정한 뒤 `tests/unit/test_release_docs.py` 자동 회귀 테스트로 검증·발행한다.

## Technical Context

- **Language/Version**: Markdown (GFM), Python 3.12 (`pytest`)
- **Primary Dependencies**: `pytest` (신규 의존성 0)
- **Constraints**: `src/` 런타임 코드 무변경, 가짜 CI 뱃지 금지, 공개 위생(`010`) 유지

## Constitution Check

- **I. TDD 필수**: PASS (`tests/unit/test_release_docs.py` 선작성 Red → 문서 수정 Green)
- **II. 오프라인 검증 우선**: PASS (100% 로컬 `pytest`)
- **V. API 키·비밀 보호 / VI. 외부 전송 최소화**: PASS (보안 경계 `Security` 전진 배치)
- **IX–XI**: PASS (위반 0건)

## Target Files

- `tests/unit/test_release_docs.py` (TDD Red→Green 회귀 검사 확장)
- `README.md` (전체 개편)
- `docs/BOARD_AB_AND_PRIVACY_REALITY.md` (GFM `**` 5건)
- `docs/FINAL_PROJECT_REPORT.md` (GFM `**` 2건 + 여백)
- `docs/PROJECT_OVERVIEW.md` (GFM `**` 1건)
- `docs/RAG_TOOLKIT_AB_REPORT.md` (GFM `**` 1건)
- `docs/CLASSROOM_LAB_GUIDE.md` (여백 `MD031` 13건)
- `docs/CLASSROOM_QUICKSTART.md` (여백 `MD022` 5건 + `MD031` 3건)
- `docs/VERIFICATION_AND_AUDIT.md` (여백 `MD022` 1건)
