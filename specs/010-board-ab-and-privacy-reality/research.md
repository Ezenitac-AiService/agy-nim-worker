# Phase 0 Research: 실측 역전 결과·교안 반영 및 코드 비노출 한계 검증

**Feature**: `010-board-ab-and-privacy-reality` | **Date**: 2026-12-20

## Research Findings & Decisions

### 1. 정본 문서 구조 (Single Source of Truth)
- **Decision**: `docs/BOARD_AB_AND_PRIVACY_REALITY.md`를 신설해 `case-07-board-ab` vs `case-06-batch-ab` 전체 실측 대조표, 역전 원인 분석, 코드 비노출 신화 vs 현실 매트릭스, 가치 재평가, 대안 아키텍처의 **단일 정본**으로 삼는다.
- **Rationale**: 여러 문서에 긴 수치 표를 중복 작성하면 수치 불일치·과장 표현 잔존 위험이 커진다. 기존 문서(`README.md`, `docs/FINAL_PROJECT_REPORT.md`, `specs/007-worker-token-efficiency/efficiency-benchmark-report.md`, `docs/CLASSROOM_LAB_GUIDE.md`)는 핵심 요약 + 정본 링크만 둔다.
- **Alternatives considered**:
  - 기존 문서들에 직접 통합: 파일 수는 적지만 단일 공유 링크가 없고 중복 수정 비용이 큼.

### 2. 기존 저장소 내 과장/오해 소지 보안 표현 실측 감사
- **Decision**: `grep` 감사로 확인된 아래 6개 파일의 오해 소지 표현을 **“워커 생성 트래픽 0바이트(프론티어·테스트·명세는 별도)”** 범위 표현으로 통일한다.
  - `README.md`: `0바이트 (완전 사내)` → `워커 트래픽 0바이트 (사내 LAN)`
  - `docs/CLASSROOM_QUICKSTART.md`: 구조·명령어는 유지하고 2곳(`코드 외부 비노출`, `외부 코드 전송 0바이트`)만 최소 정정
  - `docs/FINAL_PROJECT_REPORT.md`: `클라우드 전송 0바이트로 동일 워크플로우 실행` 등 4곳 정정 + `case-07-board-ab` 요약·링크 추가
  - `docs/CLASSROOM_LAB_GUIDE.md`: `코드 외부 비노출`, `클라우드 전송 0바이트` 정정 + 위임 판정 체크리스트 및 `case-07` 사례 연구/보안 경계 섹션 추가
  - `specs/007-worker-token-efficiency/efficiency-benchmark-report.md`: `0바이트 (완전 로컬)`, `0바이트 (완전 사내)`, `외부 전송 0바이트` 정정 + `case-07-board-ab` 역전 사례 링크 추가
  - `templates/GEMINI.md.template` & `.agents/skills/nim-worker/SKILL.md`: `zero-cloud-leakage` → `worker-only local/LAN traffic (frontier/tests/specs separate)`
- **Rationale**: 현재 구조(`src/nim_worker/core.py`, `templates/GEMINI.md.template`)는 OS 수준 권한 격리가 아닌 **프롬프트·컨텍스트 규율 계층**이므로 “완전 비노출” 표현은 사실과 어긋난다.
- **Alternatives considered**:
  - OS 수준 `read-deny` 격리 프로토타입 병행: 사용자 `FR-011` Option A 선택으로 범위 외 확정.

### 3. `case-07-board-ab` 실측 데이터 정합성 확인
- **Decision**: 정본 데이터는 이미 완료된 `gemini-helium-medium` 통제 비교 결과(`board_ab_results.json`)를 사용한다.
  - Arm A (`arm_a_solo`): `4 passed (0.11s)`, `505` lines (`db.py` 58 / `services.py` 116 / `app.py` 300 / `gunicorn.conf.py` 6 / `nginx.conf` 25), `40.72s` wall (`33.14s` inner), `input=25,671`, `cache_read=48,980`, `output=8,453`, `thinking=2,665`, `total=34,124`, weighted(`1/0.2/4`)=`69,279.0`, weighted(`1/0.1/5`)=`72,834.0`, Gemini 4 ref(`1/0.05/5`)=`70,385.0`.
  - Arm B (`arm_b_worker` + `nim-worker` MCP): `4 passed (0.05s)`, `963` lines (`db.py` 272 / `services.py` 152 / `app.py` 426 / `gunicorn.conf.py` 31 / `nginx.conf` 82), `403.74s` wall (`399.17s` inner), `input=60,911`, `cache_read=63,370`, `output=3,097`, `thinking=1,280`, `total=64,008`, weighted(`1/0.2/4`)=`85,973.0` (**+24.10%**), weighted(`1/0.1/5`)=`82,733.0` (**+13.59%**), Gemini 4 ref(`1/0.05/5`)=`79,564.5` (**+13.04%**).
  - **2026-12 공식 캐싱 근거**: Gemini 4 암묵적 캐싱 읽기 `0.05×`(95% 할인, 최소 4,096 토큰, 기본 최소 TTL 5분, `2027-01-12`부터 쓰기 `1.25×` 할증 예고). Anthropic/프론티어 캐시 TTL 시계는 응답 완료 시점이 아닌 **요청 시작 시점**부터 흐르므로 `403.74s` 실행은 최종 통합 턴 진입 전에 이미 캐시가 냉각(cold)됐음을 뜻함.
- **Rationale**: 공개 저장소에는 외부 작업 디렉터리 절대경로를 노출하지 않고 익명화된 재현 조건 + 정제 수치만 기재한다.
- **Alternatives considered**:
  - 재실행하여 `n>=3` 평균 측정: 본 스펙 범위 밖(방법론적 한계로 `n=1` 명시).

### 4. 자동 검증 전략 (TDD Red → Green)
- **Decision**: 기존 `tests/unit/test_release_docs.py`를 확장해(별도 스크립트 신설 없이 재사용) 신규 정본 문서, 수정 대상 문서, 템플릿/스킬의 (1) 필수 섹션·핵심 수치, (2) 금지 과장 문구 부재, (3) 공개 위생(`/Users/dev/`, `nvapi-`, `gsk_`, `192.168.0.175` 0건), (4) 상대 마크다운 링크 무결성을 검증한다.
- **Rationale**: 헌법 원칙 I(TDD 필수)과 II(오프라인 검증 우선)를 최소 변경으로 준수한다.
