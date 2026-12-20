# Quickstart Validation Guide: 011-rag-toolkit-batch-ab

**Feature**: `011-rag-toolkit-batch-ab` | **Date**: 2026-12-20

## 1. 오프라인 픽스처 무결성 검증 (API 키 불필요)

```bash
.venv/bin/pytest -q tests/unit/test_case08_fixture.py
```
- 기대 결과: 전체 통과 (4개 모듈 독립성, 초기 테스트 Red 확인, `tasks_*.json` 스키마 정합성, 위생 검사 0건)

## 2. 드라이런 확인 (외부 API 미호출)

```bash
.venv/bin/python benchmarks/case-08-rag-toolkit-ab/run_benchmark.py --dry-run
```
- 기대 결과: 3개 Arm(`arm_a_solo`, `arm_b_nim`, `arm_b_groq`) 실행 계획·예상 명령·SHA-256 해시만 출력, 네트워크 호출 0회

## 3. 실측 A/B 실행 (사용자 명시 승인 후에만 실행)

```bash
# 실행 전 ~/.config/nim-worker/api_key 및 groq_api_key (0600) 확인
.venv/bin/python benchmarks/case-08-rag-toolkit-ab/run_benchmark.py --execute --work-dir /tmp/case-08-run --out specs/011-rag-toolkit-batch-ab/results.json
```
- `arm_b_groq` 타임아웃(`>180s`) 또는 `HTTP 413/429` 발생 시에만 2+2 분할 배치로 재실행하고 결과에 `batch_mode: "split_2x2"` 명시

## 4. 전체 오프라인 회귀 검증

```bash
.venv/bin/pytest -q
```
- 기대 결과: 기존 103개 테스트 + 신규 픽스처 검증 테스트 모두 통과
