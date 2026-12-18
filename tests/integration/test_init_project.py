"""Integration tests for scripts/init-project.sh (TDD Red)."""

from __future__ import annotations

import os
from pathlib import Path
import stat
import subprocess
import sys

SCRIPT = Path("/Users/dev/DEV/agy-nim-worker/scripts/init-project.sh")
VENV_BIN = Path(sys.executable).parent


def _make_stub(bin_dir: Path, name: str, body: str) -> None:
    p = bin_dir / name
    p.write_text(f"#!/usr/bin/env bash\n{body}\n", encoding="utf-8")
    os.chmod(p, 0o755)


def _base_env(tmp_path: Path, bin_dir: Path | None = None) -> dict[str, str]:
    fake_home = tmp_path / "fake_home"
    fake_home.mkdir(exist_ok=True)
    env = os.environ.copy()
    env["HOME"] = str(fake_home)
    env.pop("NVIDIA_API_KEY", None)
    path_parts = [str(VENV_BIN), "/usr/bin", "/bin", "/opt/homebrew/bin"]
    if bin_dir is not None:
        path_parts.insert(0, str(bin_dir))
    env["PATH"] = ":".join(path_parts)
    return env


def test_help_and_dry_run_make_zero_mutations(tmp_path: Path) -> None:
    help_res = subprocess.run([str(SCRIPT), "--help"], capture_output=True, text=True, check=False)
    assert help_res.returncode == 0
    assert "--dry-run" in help_res.stdout

    target = tmp_path / "dry_proj"
    target.mkdir()
    dry_res = subprocess.run(
        [str(SCRIPT), str(target), "--init-git", "--test-cmd", "pytest -q", "--non-interactive", "--dry-run"],
        env=_base_env(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert dry_res.returncode == 0
    assert list(target.iterdir()) == []


def test_new_project_init_and_missing_specify_continues(tmp_path: Path) -> None:
    target = tmp_path / "새 프로젝트 공백"
    target.mkdir()
    stub_bin = tmp_path / "stubs_no_specify"
    stub_bin.mkdir()
    _make_stub(stub_bin, "agy", 'if [[ "${1:-}" == "mcp" ]]; then echo "nim-worker  stdio  enabled"; exit 0; fi')

    res = subprocess.run(
        [str(SCRIPT), str(target), "--init-git", "--test-cmd", "pytest -q", "--non-interactive"],
        env=_base_env(tmp_path, stub_bin),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    assert (target / "GEMINI.md").exists()
    assert (target / ".specify" / "memory" / "constitution.md").exists()
    hook = target / ".git" / "hooks" / "pre-commit"
    assert hook.exists() and os.access(hook, os.X_OK)
    assert (target / ".agents" / "skills" / "nim-worker" / "scripts" / "nim_worker.py").exists()
    assert (target / ".gitignore").exists()


def test_preserves_existing_files_and_is_idempotent(tmp_path: Path) -> None:
    target = tmp_path / "existing_proj"
    target.mkdir()
    subprocess.run(["git", "init"], cwd=target, check=True, capture_output=True)
    (target / "GEMINI.md").write_text("# Custom GEMINI\n", encoding="utf-8")
    (target / ".specify" / "memory").mkdir(parents=True)
    (target / ".specify" / "memory" / "constitution.md").write_text("# Custom Const\n", encoding="utf-8")
    (target / ".git" / "hooks" / "pre-commit").write_text("#!/usr/bin/env sh\necho custom\n", encoding="utf-8")
    (target / ".gitignore").write_text("dist/\n", encoding="utf-8")

    env = _base_env(tmp_path)
    r1 = subprocess.run(
        [str(SCRIPT), str(target), "--test-cmd", "pytest -q", "--skip-speckit", "--non-interactive"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r1.returncode == 0, r1.stderr
    assert (target / "GEMINI.md").read_text(encoding="utf-8") == "# Custom GEMINI\n"
    assert (target / ".specify" / "memory" / "constitution.md").read_text(encoding="utf-8") == "# Custom Const\n"
    assert (target / ".git" / "hooks" / "pre-commit").read_text(encoding="utf-8") == "#!/usr/bin/env sh\necho custom\n"
    assert (target / ".nim-worker-init" / "GEMINI.md.proposed").exists()
    assert (target / ".nim-worker-init" / "MERGE_GUIDE.md").exists()

    guide_before = (target / ".nim-worker-init" / "MERGE_GUIDE.md").read_text(encoding="utf-8")
    gi_before = (target / ".gitignore").read_text(encoding="utf-8")

    r2 = subprocess.run(
        [str(SCRIPT), str(target), "--test-cmd", "pytest -q", "--skip-speckit", "--non-interactive"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r2.returncode == 0
    assert (target / ".nim-worker-init" / "MERGE_GUIDE.md").read_text(encoding="utf-8") == guide_before
    assert (target / ".gitignore").read_text(encoding="utf-8") == gi_before


def test_core_hooks_path_husky_detection_and_local_only_exclude(tmp_path: Path) -> None:
    target = tmp_path / "husky_proj"
    target.mkdir()
    subprocess.run(["git", "init"], cwd=target, check=True, capture_output=True)
    subprocess.run(["git", "config", "--local", "core.hooksPath", ".husky"], cwd=target, check=True, capture_output=True)

    res = subprocess.run(
        [str(SCRIPT), str(target), "--test-cmd", "pytest -q", "--local-only", "--skip-speckit", "--non-interactive"],
        env=_base_env(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    assert not (target / ".git" / "hooks" / "pre-commit").exists()
    assert "core.hooksPath" in res.stdout
    exclude = (target / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    assert "# nim-worker:start" in exclude


def test_skill_modes_and_broken_symlink_preservation(tmp_path: Path) -> None:
    # symlink mode + idempotency
    sym_proj = tmp_path / "sym_proj"
    sym_proj.mkdir()
    subprocess.run(["git", "init"], cwd=sym_proj, check=True, capture_output=True)
    env = _base_env(tmp_path)
    r_sym1 = subprocess.run(
        [str(SCRIPT), str(sym_proj), "--skill-mode", "symlink", "--skip-speckit", "--test-cmd", "pytest -q", "--non-interactive"],
        env=env, capture_output=True, text=True, check=False,
    )
    assert r_sym1.returncode == 0, r_sym1.stderr
    assert (sym_proj / ".agents" / "skills" / "nim-worker").is_symlink()

    r_sym2 = subprocess.run(
        [str(SCRIPT), str(sym_proj), "--skill-mode", "symlink", "--skip-speckit", "--test-cmd", "pytest -q", "--non-interactive"],
        env=env, capture_output=True, text=True, check=False,
    )
    assert r_sym2.returncode == 0

    # broken symlink preserved (not overwritten)
    brk_proj = tmp_path / "brk_proj"
    brk_proj.mkdir()
    subprocess.run(["git", "init"], cwd=brk_proj, check=True, capture_output=True)
    (brk_proj / ".agents" / "skills").mkdir(parents=True)
    broken = brk_proj / ".agents" / "skills" / "nim-worker"
    broken.symlink_to(tmp_path / "nonexistent_target")
    r_brk = subprocess.run(
        [str(SCRIPT), str(brk_proj), "--skill-mode", "copy", "--skip-speckit", "--test-cmd", "pytest -q", "--non-interactive"],
        env=env, capture_output=True, text=True, check=False,
    )
    assert r_brk.returncode == 0
    assert broken.is_symlink() and not broken.exists()

    # skip mode creates nothing
    skip_proj = tmp_path / "skip_proj"
    skip_proj.mkdir()
    subprocess.run(["git", "init"], cwd=skip_proj, check=True, capture_output=True)
    r_skip = subprocess.run(
        [str(SCRIPT), str(skip_proj), "--skill-mode", "skip", "--skip-speckit", "--test-cmd", "pytest -q", "--non-interactive"],
        env=env, capture_output=True, text=True, check=False,
    )
    assert r_skip.returncode == 0
    assert not (skip_proj / ".agents" / "skills" / "nim-worker").exists()


def test_forbidden_paths_whitelist_warning_and_0644_secret_masking(tmp_path: Path) -> None:
    env = _base_env(tmp_path)
    bad_res = subprocess.run([str(SCRIPT), "/", "--non-interactive"], env=env, capture_output=True, text=True, check=False)
    assert bad_res.returncode == 1

    missing_arg = subprocess.run(
        [str(SCRIPT), str(tmp_path / "p_missing"), "--non-interactive"],
        env=env, capture_output=True, text=True, check=False,
    )
    assert missing_arg.returncode == 1

    # 0644 fake api_key never exposed + unsupported runner warning
    fake_cfg = Path(env["HOME"]) / ".config" / "nim-worker"
    fake_cfg.mkdir(parents=True)
    secret = "nvapi-must-never-appear-in-init-output"
    kf = fake_cfg / "api_key"
    kf.write_text(secret, encoding="utf-8")
    os.chmod(kf, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)

    proj = tmp_path / "warn_proj"
    proj.mkdir()
    res = subprocess.run(
        [str(SCRIPT), str(proj), "--init-git", "--test-cmd", "uv run pytest", "--skip-speckit", "--non-interactive"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0
    combined = res.stdout + res.stderr
    assert secret not in combined
    assert "0o644" in combined or "chmod 600" in combined
    assert "whitelist" in combined.lower() or "화이트리스트" in combined


def test_specify_init_uses_noninteractive_force_and_script_py_flags(tmp_path: Path) -> None:
    target = tmp_path / "speckit_flags_proj"
    target.mkdir()
    stub_bin = tmp_path / "stubs_specify"
    stub_bin.mkdir()
    args_log = tmp_path / "specify_args.txt"
    _make_stub(
        stub_bin,
        "specify",
        f'echo "$*" > "{args_log}"\nmkdir -p .specify/memory\nexit 0',
    )

    res = subprocess.run(
        [str(SCRIPT), str(target), "--init-git", "--test-cmd", "pytest -q", "--non-interactive"],
        env=_base_env(tmp_path, stub_bin),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    recorded = args_log.read_text(encoding="utf-8")
    assert "--force" in recorded
    assert "--script py" in recorded
    assert "--ignore-agent-tools" in recorded
