# Contracts: Public Release Documentation (`005-github-release-docs`)

**Feature**: `005-github-release-docs` | **Date**: 2026-12-18

1. **`README.md`**: Overview, Frontier/Worker role split, architecture/directory map, quickstart (`uv venv`, `pytest`, `mcp_register`, `init-project.sh`), Top 5 model summary, links to `docs/PROJECT_OVERVIEW.md`, `docs/VERIFICATION_AND_AUDIT.md`, `LICENSE`, and educational/AS-IS/no-maintenance notice.
2. **`LICENSE`**: Standard MIT License (`2026 Ezenitac-AiService`) + Educational/AS-IS/No-Maintenance notice.
3. **`docs/PROJECT_OVERVIEW.md`**: Core module responsibilities (`src/nim_worker/*`), MCP/Skill contract parity, `scripts/init-project.sh` lossless/idempotent design, 8 Constitution security/isolation boundaries.
4. **`docs/VERIFICATION_AND_AUDIT.md`**: 4-layer offline test pyramid (`69+` tests), live pilot audit (`AUD-001`–`AUD-004` + fixes), Stage 1 (33 models) & Stage 2 (Top 5 long-code, large-context, reasoning vs non-reasoning) results, limitations & backlog.
