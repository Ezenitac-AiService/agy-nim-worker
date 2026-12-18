# Contracts: Classroom Lab Guide (`008-classroom-lab-guide`)

**Feature**: `008-classroom-lab-guide` | **Date**: 2026-12-18

## 1. `docs/CLASSROOM_LAB_GUIDE.md` Required Sections

1. **사전 환경 구성 & `init-project.sh` 초기화** (가상환경, `0600` 키, `config.json` 3종 프로필, MCP 등록, 새 프로젝트 초기화)
2. **핵심 원리: `/speckit-implement` 실행 시 워커는 어떻게 호출되는가?** (자동 MCP 위임 흐름 다이어그램, 프론티어 단독 vs 워커 위임 분기, 수동 `tdd-batch` 폴백, 호출 확인법)
3. **1부: 단일 관통 미니 프로젝트 실습** (`/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement` → `/speckit-converge` + 재현용 `tasks.md`/`tasks.json`/테스트 스니펫)
4. **2부: 내 프로젝트 적용용 범용 프롬프트 템플릿** (ML/DL/LLM/RAG 등 자유 주제 적용)
5. **3부: `team_gpu`(사내 LAN) 전환 실습 및 트러블슈팅 (5종+)**

## 2. Preservation & Hygiene Contract

- `docs/CLASSROOM_QUICKSTART.md` MUST remain byte-for-byte unchanged.
- `README.md` MUST link to `docs/CLASSROOM_LAB_GUIDE.md`.
- `tests/unit/test_release_docs.py` MUST verify `docs/CLASSROOM_LAB_GUIDE.md` required sections, valid relative links, zero `/Users/dev/`, zero `nvapi-`/`gsk_`, and zero hardcoded private LAN IPs (`192.168.0.175`).
