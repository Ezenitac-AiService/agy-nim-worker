# Quickstart Validation Guide: 010-board-ab-and-privacy-reality

**Feature**: `010-board-ab-and-privacy-reality` | **Date**: 2026-12-20

## Prerequisites

- Repo root: `agy-nim-worker`
- Virtual environment with `pytest` installed (`.venv/bin/pytest`)

## Validation Steps

1. **문서 정합성·위생·과장 표현 차단 테스트 (TDD Red → Green)**:
   ```bash
   .venv/bin/pytest -q tests/unit/test_release_docs.py
   ```
   - 기대 결과: 전체 통과 (필수 문서·수치·보안 경계 문구 존재, 금지 과장 표현 0건, 민감 정보·개인 경로·내부 IP 0건, 상대 링크 깨짐 0건)

2. **전체 오프라인 테스트 회귀 검증**:
   ```bash
   .venv/bin/pytest -q
   ```
   - 기대 결과: 기존 테스트 포함 전체 통과 (회귀 0건)

3. **`CLASSROOM_QUICKSTART.md` 최소 변경 확인**:
   ```bash
   git diff docs/CLASSROOM_QUICKSTART.md
   ```
   - 기대 결과: 보안 표현 2줄 최소 정정 외 구조·명령어 변경 0건

4. **과장 문구 잔존 광역 교차 점검** (`T002`의 지정 8파일 검증을 보완):
   ```bash
   grep -rnE "완전 사내|완전 로컬|zero[[:space:]-]+cloud[[:space:]-]+leakage|클라우드 전송 0바이트로 동일|(클라우드|외부)[[:space:]]*(코드[[:space:]]*)?전송[[:space:]]*\*{0,2}0바이트\*{0,2}|코드[[:space:]]*외부[[:space:]]*비노출" README.md docs/ templates/ .agents/skills/nim-worker/SKILL.md specs/007-worker-token-efficiency/efficiency-benchmark-report.md
   ```
   - 기대 결과: 출력 없음 (exit code 1)

5. **GitHub `main` 발행 확인**:
   ```bash
   git status
   git push origin main
   ```
   - 기대 결과: clean working tree, `origin/main` 반영 완료 (기존 `v1.0.0` 릴리스 유지)
