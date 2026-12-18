# Quickstart & Validation Guide: scripts/init-project.sh

**Feature**: `002-init-project-script` | **Date**: 2026-12-18

## 1. Run Offline Automated Test Pyramid

```bash
.venv/bin/pytest -q tests/unit/test_init_helper.py tests/integration/test_init_project.py tests/e2e/test_new_project_mcp_flow.py
```

## 2. Dry-Run Preview on a New Temp Project

```bash
./scripts/init-project.sh /tmp/demo-proj --init-git --test-cmd "pytest -q" --non-interactive --dry-run
```

## 3. Apply Offline Initialization & Verify

```bash
./scripts/init-project.sh /tmp/demo-proj --init-git --test-cmd "pytest -q" --non-interactive
```

## 4. Approval-Gated Live Smoke (`--live-smoke`)

Only run with explicit user approval when testing against live `https://integrate.api.nvidia.com/v1`:

```bash
./scripts/init-project.sh /tmp/demo-proj --init-git --test-cmd "pytest -q" --non-interactive --live-smoke
```
