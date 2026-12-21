# Data Model: `012-readme-modernization`

## Entities

### `ReadmeBadge`
- `label`: `Release` | `Python` | `Tests` | `License` | `Scope`
- `style`: `flat` (all 5 unified)
- `target_url`: real existing repo file, heading anchor, or GitHub Release URL

### `ReadmeSectionOrder`
Ordered list of 8 top-level `##` headings:
1. `## 1. 배경 및 핵심 실측 결론`
2. `## 2. 보안 및 프라이버시 경계`
3. `## 3. 설치`
4. `## 4. 사용법`
5. `## 5. 역할 분담 및 디렉터리 구조`
6. `## 6. 모델 및 백엔드 벤치마크`
7. `## 7. 상세 문서`
8. `## 8. 라이선스`

### `MarkdownQualityChecks` (automated in `tests/unit/test_release_docs.py`)
- `badge_count <= 5`, all wrapped in markdown links, `style=flat`, zero `actions/workflows/` fake CI badges
- `toc_anchors_valid`: every `(#anchor)` in `README.md` TOC resolves to a matching heading
- `section_order_exact`: 8 `##` headings appear in exact order
- `gfm_korean_bold_bugs == 0`: regex `[^\s*][)\]\`”’"']\*\*[가-힣A-Za-z0-9]` across `README.md` + all 7 `docs/*.md`
- `spacing_md022_md031 == 0`: blank line after headings and before/after code fences across `README.md` + all 7 `docs/*.md`
