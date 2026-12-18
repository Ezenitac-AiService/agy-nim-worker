"""Unit tests for scripts/init_helper.py (TDD Red)."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path("/Users/dev/DEV/agy-nim-worker/scripts")))
from init_helper import (  # type: ignore[import-not-found]
    PathValidationError,
    append_marker_block,
    check_key_permissions,
    check_test_cmd_whitelist,
    render_template_literal,
    stage_merge_proposal,
    validate_target_dir,
)


def test_validate_target_dir_rejects_forbidden_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    source_repo = tmp_path / "agy-nim-worker"
    source_repo.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))

    for bad in [
        "",
        "/",
        str(fake_home),
        str(source_repo),
        str(fake_home / ".config"),
        str(fake_home / ".config" / "nim-worker"),
        str(fake_home / ".gemini"),
        str(fake_home / ".gemini" / "config"),
    ]:
        with pytest.raises(PathValidationError):
            validate_target_dir(bad, source_repo)


def test_validate_target_dir_allows_new_nonexistent_and_korean_space_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    source_repo = tmp_path / "agy-nim-worker"
    source_repo.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))

    new_proj = tmp_path / "새 프로젝트 공백"
    resolved = validate_target_dir(str(new_proj), source_repo)
    assert resolved == Path(os.path.realpath(new_proj))


def test_render_template_literal_handles_special_characters() -> None:
    tpl = 'TEST_CMD="${NIM_PRECOMMIT_TEST_CMD:-pytest -q}"\n'
    out = render_template_literal(tpl, test_cmd="npm test -- /tmp/a&b;c", test_dir="특수 테스트", extra_secrets=[".env.local"])
    assert "npm test -- /tmp/a&b;c" in out
    assert "pytest -q" not in out


def test_stage_merge_proposal_preserves_original_and_is_deterministic(tmp_path: Path) -> None:
    target_file = tmp_path / "GEMINI.md"
    target_file.write_text("# Existing Project\nDo not overwrite me.\n", encoding="utf-8")
    staging_dir = tmp_path / ".nim-worker-init"

    proposed_1 = stage_merge_proposal(
        target_root=tmp_path,
        rel_path="GEMINI.md",
        original_text=target_file.read_text(encoding="utf-8"),
        new_text="# Antigravity + NIM\nNew rules.\n",
        staging_dir=staging_dir,
    )
    guide_1 = (staging_dir / "MERGE_GUIDE.md").read_text(encoding="utf-8")
    assert proposed_1.exists()
    assert "--- a/GEMINI.md" in guide_1
    assert target_file.read_text(encoding="utf-8") == "# Existing Project\nDo not overwrite me.\n"

    # Reset and re-run merge guide deterministically -> no duplicate sections
    stage_merge_proposal(
        target_root=tmp_path,
        rel_path="GEMINI.md",
        original_text=target_file.read_text(encoding="utf-8"),
        new_text="# Antigravity + NIM\nNew rules.\n",
        staging_dir=staging_dir,
        reset_guide=True,
    )
    guide_2 = (staging_dir / "MERGE_GUIDE.md").read_text(encoding="utf-8")
    assert guide_2.count("--- a/GEMINI.md") == 1


def test_append_marker_block_is_idempotent(tmp_path: Path) -> None:
    gi = tmp_path / ".gitignore"
    gi.write_text("node_modules/\n", encoding="utf-8")

    st1 = append_marker_block(gi, [".nim-worker-init/", ".env*", "*.key"])
    st2 = append_marker_block(gi, [".nim-worker-init/", ".env*", "*.key"])

    assert st1 == "updated"
    assert st2 == "already_applied"
    content = gi.read_text(encoding="utf-8")
    assert content.count("# nim-worker:start") == 1
    assert content.startswith("node_modules/\n")


def test_check_test_cmd_whitelist_warns_on_unsupported_runner(tmp_path: Path) -> None:
    ok_res, ok_msg = check_test_cmd_whitelist("pytest -q", tmp_path)
    assert ok_res is True
    assert ok_msg is None

    bad_res, bad_msg = check_test_cmd_whitelist("uv run pytest", tmp_path)
    assert bad_res is False
    assert bad_msg is not None
    assert "whitelist" in bad_msg.lower() or "화이트리스트" in bad_msg


def test_check_key_permissions_never_exposes_secret(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_home = tmp_path / "home"
    cfg_dir = fake_home / ".config" / "nim-worker"
    cfg_dir.mkdir(parents=True)
    key_file = cfg_dir / "api_key"
    secret = "nvapi-helper-secret-9999"
    key_file.write_text(secret, encoding="utf-8")
    os.chmod(key_file, 0o644)
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)

    status, msg = check_key_permissions()
    assert status == "insecure_permissions"
    assert "0o644" in msg
    assert secret not in msg
