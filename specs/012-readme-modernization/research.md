# Phase 0 Research: `012-readme-modernization`

## Key Decisions
1. **5 Non-Fragile Clickable Badges (`style=flat`)**:
   - `Release` (`v1.0.0`) → `https://github.com/Ezenitac-AiService/agy-nim-worker/releases/tag/v1.0.0`
   - `Python` (`3.12+`) → `pyproject.toml`
   - `Tests` (`pytest (offline)`) → `#3-설치` (static label prevents stale count mismatch when tests are added!)
   - `License` (`MIT`) → `LICENSE`
   - `Scope` (`Educational · AS IS`) → `#8-라이선스`
   - Zero fake GitHub Actions CI badges (no `.github/workflows/` exists).
2. **Standard Readme 8-Section Order**:
   1. `배경 및 핵심 실측 결론` (incl. 3-step reading guide & 3-case matrix)
   2. `보안 및 프라이버시 경계` (placed BEFORE Install/Usage per Standard Readme)
   3. `설치` (`uv venv`, offline `pytest`, `0600` key, `mcp_register`)
   4. `사용법` (`init-project.sh`, `MCP` vs `Skill CLI` + `--tasks-file` array `[...]`)
   5. `역할 분담 및 디렉터리 구조` (`<details>` collapsible tree)
   6. `모델 및 백엔드 벤치마크` (Top 5 screening + 3-backend/5-model summary)
   7. `상세 문서` (all `docs/` 7, `benchmarks/`, `results_summary.json`, `constitution.md`, `LICENSE`)
   8. `라이선스` (`MIT`, educational, AS IS, no maintenance)
3. **GFM Korean `**` Flanking-Delimiter Fixes (10 actual hits)**:
   - Rule: Never place punctuation (`)`, `”`, `"`, `` ` ``) immediately before closing `**` when followed directly by a Hangul particle (CommonMark Rule 2b). Move punctuation outside `**...**` or separate with clean spacing / plain text.
   - Files: `README.md` (1), `BOARD_AB_AND_PRIVACY_REALITY.md` (5), `FINAL_PROJECT_REPORT.md` (2), `PROJECT_OVERVIEW.md` (1), `RAG_TOOLKIT_AB_REPORT.md` (1).
4. **Block Spacing Normalization (`MD022` / `MD031` / `MD032` / `MD058`)**:
   - Ensure blank line after headings, before/after fenced code blocks, and around lists/tables where missing across `README.md` + `docs/` (7 files).
