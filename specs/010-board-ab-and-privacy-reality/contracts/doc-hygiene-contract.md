# Contract: Public Documentation Hygiene & Privacy Wording

**Feature**: `010-board-ab-and-privacy-reality` | **Date**: 2026-12-20

## 1. Inspected File Scope

- New canonical doc: `docs/BOARD_AB_AND_PRIVACY_REALITY.md`
- Updated docs:
  - `README.md`
  - `docs/FINAL_PROJECT_REPORT.md`
  - `docs/CLASSROOM_LAB_GUIDE.md`
  - `docs/CLASSROOM_QUICKSTART.md` (security phrasing 2 lines only; structure & commands preserved)
  - `specs/007-worker-token-efficiency/efficiency-benchmark-report.md`
- Updated rule templates:
  - `templates/GEMINI.md.template`
  - `.agents/skills/nim-worker/SKILL.md`

## 2. Forbidden Patterns (Zero Tolerance)

All inspected public files MUST NOT contain:
1. Personal absolute paths: `/Users/dev/`
2. API key prefixes: `nvapi-`, `gsk_`
3. Real internal LAN GPU IP: `192.168.0.175`
4. Misleading absolute privacy claims (without worker-only scoping):
   - Literal phrases: `완전 사내`, `완전 로컬`, `클라우드 전송 0바이트로 동일`
   - Generalised regex (catches bold markdown, hyphen/space & phrasing variants):
     - `zero[\s-]+cloud[\s-]+leakage` (catches both `zero-cloud-leakage` and `zero cloud leakage`)
     - `(클라우드|외부)\s*(코드\s*)?전송\s*\*{0,2}0바이트\*{0,2}`
     - `코드\s*외부\s*비노출`
   - Allowed scoped form: **“워커 생성 트래픽 0바이트(프론티어·테스트·명세는 별도)”** (note: does NOT match any forbidden regex above).
   - **False-positive prevention (`Q1`)**: In the canonical debunking SSOT (`docs/BOARD_AB_AND_PRIVACY_REALITY.md`), refer to debunked claims descriptively (e.g., “전체 워크플로우 비노출 보장”) instead of verbatim forbidden strings, so the hygiene check applies uniformly to all 8 files without fragile exemptions.

> **Scope note**: `T002` (`tests/unit/test_release_docs.py`) strictly verifies the 8 files listed in Section 1; `T013` runs the broader `quickstart.md` Step 4 `grep` across `README.md`, `docs/`, `templates/`, `.agents/skills/nim-worker/SKILL.md`, and `specs/007-worker-token-efficiency/efficiency-benchmark-report.md`.

## 3. Required Canonical Terminology

- Local/LAN profile traffic claim: **“워커 생성 트래픽 0바이트(프론티어·테스트·명세는 별도)”** (or English equivalent: `worker-only local/LAN traffic (frontier/tests/specs separate)`).
- Cost metric disclaimer: 비교용 가중 지표(`1×/0.2×/4×`, `1×/0.1×/5×`)이며 공급사 정액제 실제 차감 산식이 아님을 명시.

## 4. Relative Link Integrity

Every relative Markdown link `[label](target)` inside inspected `.md` files (excluding `http://`, `https://`, `mailto:`, `#`) MUST resolve to an existing path in the repository.
