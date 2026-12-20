# Quickstart: 009-readonly-scout

**Feature**: `009-readonly-scout` | **Date**: 2026-12-20

```bash
# 1. Offline TDD tests for v0.1 stdlib Skill (uses plain python3 or .venv/bin/pytest)
.venv/bin/pytest -q tests/unit/test_scout_offline.py

# 2. Offline tests for v0.2 thin MCP adapter (list_tools, non-blocking, stdout hygiene, masking)
.venv/bin/pytest -q tests/unit/test_scout_mcp_adapter.py

# 3. Full offline regression suite
.venv/bin/pytest -q
```
