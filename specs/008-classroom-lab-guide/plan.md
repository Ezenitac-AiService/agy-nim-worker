# Implementation Plan: 훈련생용 Spec Kit + 워커 실전 실습 안내서 (`008-classroom-lab-guide`)

**Branch**: `008-classroom-lab-guide` | **Date**: 2026-12-18 | **Spec**: [spec.md](./spec.md)

## Summary

기존 5분 요약 카드([CLASSROOM_QUICKSTART.md](../../docs/CLASSROOM_QUICKSTART.md))를 원본 그대로 보존한 채, 훈련생이 **환경 구성 → `init-project.sh` → `/speckit-specify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-implement` (자동 MCP 워커 호출 원리 및 수동 CLI 폴백) → 워커 동작 확인 → `team_gpu` LAN 전환 & 트러블슈팅**까지 막힘 없이 완주할 수 있는 상세 실습 안내서([docs/CLASSROOM_LAB_GUIDE.md](../../docs/CLASSROOM_LAB_GUIDE.md))를 작성한다. 구성은 **1부: 단일 관통 미니 프로젝트 예제**(소형 프론티어 단독 + `150줄+` `nim_tdd_batch` 혼합)와 **2부: 내 프로젝트 적용용 범용 프롬프트 템플릿**으로 이루어지며, `tests/unit/test_release_docs.py` TDD를 통해 필수 섹션·상대 링크·시크릿/경로 위생을 자동 검증한다.

## Technical Context

- **Deliverables**: `docs/CLASSROOM_LAB_GUIDE.md`, `README.md` (link addition), `tests/unit/test_release_docs.py` (TDD verification).
- **Testing**: Offline TDD (`[TEST]` Red in `tests/unit/test_release_docs.py` → `[IMPL]` Green writing `docs/CLASSROOM_LAB_GUIDE.md` & linking `README.md` → full `.venv/bin/pytest -q`).
- **Constraints**: Zero modification to `docs/CLASSROOM_QUICKSTART.md`; zero `/Users/dev/`, `nvapi-`, `gsk_`, or real internal IP leakage.

## Constitution Check

| Principle | Gate Requirement | Status |
|---|---|---|
| **I. TDD 필수** | `tests/unit/test_release_docs.py`에 실패 테스트(`[TEST]`) 먼저 추가 후 문서 작성 | PASS |
| **II. 오프라인 모의 검증 우선** | 전체 문서·링크·위생 검증이 오프라인 `pytest`로 100% 통과 | PASS |
| **III. 실측 기반 설계** | 실제 존재하는 CLI 플래그(`init-project.sh`, `nim_worker.py tdd-batch`, `nim_tdd_batch`)만 안내 | PASS |
| **V. API 키·비밀 보호** | 모든 예시는 안전 플레이스홀더 사용, 실키/절대경로/실IP 0건 검증 | PASS |
| **IX. 컨텍스트·토큰 규율** | `150줄+`/배치 기준, `180s` 타임아웃, `quality_gate` 무재읽기 원칙 정확히 교육 | PASS |
| **XI. Provider-Agnostic 프로필** | `nim`, `groq`, `team_gpu`(`private_lan`, `reasoning_effort="none"`) 전환 실습 포함 | PASS |

## Project Structure

```text
docs/
├── CLASSROOM_QUICKSTART.md       # UNCHANGED (5-min quick card)
└── CLASSROOM_LAB_GUIDE.md        # NEW: Comprehensive step-by-step lab guide (Part 1 + Part 2 + Troubleshooting)
README.md                         # UPDATE: Add link to docs/CLASSROOM_LAB_GUIDE.md
tests/unit/
└── test_release_docs.py          # EXTEND [TEST]: Verify CLASSROOM_LAB_GUIDE.md sections, links, hygiene
```

## Complexity Tracking

> No Constitution Check violations; table intentionally empty.
