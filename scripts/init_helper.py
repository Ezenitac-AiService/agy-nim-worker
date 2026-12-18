#!/usr/bin/env python3
"""Safe path validation, literal template rendering, diff staging, and checks for init-project.sh."""

from __future__ import annotations

import argparse
import difflib
import json
import os
from pathlib import Path
import stat
import sys

# Ensure nim_worker.security is importable even when invoked with system python3.
_REPO_SRC = Path(__file__).resolve().parents[1] / "src"
if _REPO_SRC.exists() and str(_REPO_SRC) not in sys.path:
    sys.path.insert(0, str(_REPO_SRC))

from nim_worker.security import SecurityError, validate_test_command  # noqa: E402

MARKER_START = "# nim-worker:start"
MARKER_END = "# nim-worker:end"

DEFAULT_IGNORE_PATTERNS = [
    ".nim-worker-init/",
    ".env*",
    "*.pem",
    "*.key",
    "*secret*",
    "*credential*",
    "id_rsa*",
]


class PathValidationError(ValueError):
    """Raised when TARGET_DIR is empty or points to a forbidden system/config location."""


def validate_target_dir(raw_target: str, source_repo: Path) -> Path:
    """Resolve TARGET_DIR with os.path.realpath (handles nonexistent paths) and block dangerous locations."""
    if not raw_target or not raw_target.strip():
        raise PathValidationError("TARGET_DIR cannot be empty")

    resolved = Path(os.path.realpath(os.path.expanduser(raw_target)))
    source_resolved = Path(os.path.realpath(source_repo))
    home_resolved = Path(os.path.realpath(os.environ.get("HOME", str(Path.home()))))

    forbidden_exact = {Path("/"), home_resolved, source_resolved}
    if resolved in forbidden_exact:
        raise PathValidationError(f"Forbidden TARGET_DIR: {resolved}")

    for prefix in (home_resolved / ".config", home_resolved / ".gemini"):
        if resolved == prefix or prefix in resolved.parents:
            raise PathValidationError(f"Forbidden TARGET_DIR under {prefix}: {resolved}")

    return resolved


def render_template_literal(
    template_text: str,
    test_cmd: str = "pytest -q",
    test_dir: str = "tests",
    extra_secrets: list[str] | None = None,
    template_name: str = "",
) -> str:
    """Perform safe literal substitutions without eval or sed delimiter hazards."""
    rendered = template_text.replace(":-pytest -q}", f":-{test_cmd}}}")
    extras = ", ".join(p for p in (extra_secrets or []) if p.strip())
    if template_name == "GEMINI.md.template":
        block = (
            f"\n{MARKER_START}\n"
            f"- Default test command: `{test_cmd}`\n"
            f"- Test directory: `{test_dir}`\n"
        )
        if extras:
            block += f"- Extra sensitive patterns: `{extras}`\n"
        block += f"{MARKER_END}\n"
        rendered = rendered.rstrip("\n") + "\n" + block
    elif template_name == "constitution-tdd.md.template":
        rendered = (
            f"{MARKER_START}\n"
            + rendered.rstrip("\n")
            + f"\n- 검증 테스트 명령: `{test_cmd}` (대상 경로: `{test_dir}`)\n"
            + f"{MARKER_END}\n"
        )
    return rendered


def stage_merge_proposal(
    target_root: Path,
    rel_path: str,
    original_text: str,
    new_text: str,
    staging_dir: Path,
    reset_guide: bool = False,
) -> Path:
    """Write a .proposed file and deterministic unified diff into .nim-worker-init/MERGE_GUIDE.md."""
    staging_dir.mkdir(parents=True, exist_ok=True)
    safe_name = rel_path.replace("/", "__")
    proposed_path = staging_dir / f"{safe_name}.proposed"
    proposed_path.write_text(new_text, encoding="utf-8")

    guide_path = staging_dir / "MERGE_GUIDE.md"
    if reset_guide or not guide_path.exists():
        guide_path.write_text(
            "# nim-worker Merge Guide\n\n"
            "Existing files were preserved without modification. Review the diffs below and merge manually.\n\n",
            encoding="utf-8",
        )

    diff_lines = list(
        difflib.unified_diff(
            original_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=f"a/{rel_path}",
            tofile=f"b/{rel_path} (proposed)",
        )
    )
    diff_text = "".join(diff_lines) if diff_lines else "(identical)\n"
    section = (
        f"## `{rel_path}`\n\n"
        f"- Proposed file: `.nim-worker-init/{safe_name}.proposed`\n\n"
        f"```diff\n{diff_text}```\n\n"
    )
    with open(guide_path, "a", encoding="utf-8") as fh:
        fh.write(section)

    _ = target_root
    return proposed_path


def append_marker_block(ignore_file: Path, patterns: list[str]) -> str:
    """Idempotently append missing ignore patterns inside a nim-worker marker block."""
    existing = ignore_file.read_text(encoding="utf-8") if ignore_file.exists() else ""
    if MARKER_START in existing and MARKER_END in existing:
        return "already_applied"

    existing_lines = {line.strip() for line in existing.splitlines()}
    to_add = [p for p in patterns if p.strip() and p.strip() not in existing_lines]
    if not to_add:
        return "already_applied"

    ignore_file.parent.mkdir(parents=True, exist_ok=True)
    prefix = "" if (not existing or existing.endswith("\n")) else "\n"
    block = "\n".join([MARKER_START, *to_add, MARKER_END]) + "\n"
    ignore_file.write_text(existing + prefix + block, encoding="utf-8")
    return "updated"


def check_test_cmd_whitelist(test_cmd: str, repo_root: Path) -> tuple[bool, str | None]:
    """Validate test_cmd against nim_worker.security.ALLOWED_RUNNERS without halting execution."""
    try:
        validate_test_command(test_cmd, repo_root)
        return True, None
    except SecurityError as exc:
        return False, (
            f"Test command {test_cmd!r} is outside worker_core whitelist ({exc}). "
            "Supported runners: pytest, python -m pytest, python3 -m pytest, npm test, cargo test, go test."
        )


def check_key_permissions() -> tuple[str, str]:
    """Inspect NVIDIA_API_KEY presence and ~/.config/nim-worker/api_key 0600 permissions without reading value."""
    if os.environ.get("NVIDIA_API_KEY", "").strip():
        return "ok_env", "NVIDIA_API_KEY is set in environment (value hidden)"

    home = Path(os.path.realpath(os.environ.get("HOME", str(Path.home()))))
    key_file = home / ".config" / "nim-worker" / "api_key"
    try:
        if not key_file.exists():
            return "missing", f"API key not found at {key_file} and NVIDIA_API_KEY is unset"
        mode = stat.S_IMODE(key_file.stat().st_mode)
    except OSError as exc:
        return "unreadable", f"Cannot inspect {key_file} ({exc})"

    mode_str = oct(mode)
    if mode & 0o177 != 0:
        return "insecure_permissions", f"Insecure permissions {mode_str} on {key_file}; run `chmod 600 {key_file}`"
    return "ok_file", f"API key file present at {key_file} with mode {mode_str}"


def _cli() -> int:
    parser = argparse.ArgumentParser(description="Helper for init-project.sh")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate-target")
    p_val.add_argument("--target", required=True)
    p_val.add_argument("--source-repo", required=True)

    p_apply = sub.add_parser("apply-file")
    p_apply.add_argument("--target-root", required=True)
    p_apply.add_argument("--rel-path", required=True)
    p_apply.add_argument("--template-path", required=True)
    p_apply.add_argument("--test-cmd", default="pytest -q")
    p_apply.add_argument("--test-dir", default="tests")
    p_apply.add_argument("--extra-secrets", default="")
    p_apply.add_argument("--dry-run", action="store_true")
    p_apply.add_argument("--reset-guide", action="store_true")
    p_apply.add_argument("--executable", action="store_true")

    p_ign = sub.add_parser("append-ignore")
    p_ign.add_argument("--file", required=True)
    p_ign.add_argument("--extra-secrets", default="")
    p_ign.add_argument("--dry-run", action="store_true")

    p_wl = sub.add_parser("check-whitelist")
    p_wl.add_argument("--test-cmd", required=True)
    p_wl.add_argument("--repo-root", required=True)

    sub.add_parser("check-key")

    p_sym = sub.add_parser("same-symlink")
    p_sym.add_argument("--link-path", required=True)
    p_sym.add_argument("--expected-target", required=True)

    args = parser.parse_args()
    if args.cmd == "validate-target":
        try:
            resolved = validate_target_dir(args.target, Path(args.source_repo))
            print(str(resolved))
            return 0
        except PathValidationError as exc:
            print(str(exc), file=sys.stderr)
            return 1

    if args.cmd == "apply-file":
        target_root = Path(args.target_root)
        dst = target_root / args.rel_path
        tpl_path = Path(args.template_path)
        extras = [s.strip() for s in args.extra_secrets.split(",") if s.strip()]
        rendered = render_template_literal(
            tpl_path.read_text(encoding="utf-8"),
            test_cmd=args.test_cmd,
            test_dir=args.test_dir,
            extra_secrets=extras,
            template_name=tpl_path.name,
        )
        if not dst.exists() and not dst.is_symlink():
            if not args.dry_run:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(rendered, encoding="utf-8")
                if args.executable:
                    os.chmod(dst, 0o755)
            print(json.dumps({"status": "created", "target": args.rel_path}))
            return 0

        existing_text = dst.read_text(encoding="utf-8", errors="replace") if dst.is_file() else ""
        if existing_text == rendered or (MARKER_START in existing_text and MARKER_END in existing_text):
            print(json.dumps({"status": "already_applied", "target": args.rel_path}))
            return 0

        staging_dir = target_root / ".nim-worker-init"
        if not args.dry_run:
            proposed = stage_merge_proposal(
                target_root=target_root,
                rel_path=args.rel_path,
                original_text=existing_text,
                new_text=rendered,
                staging_dir=staging_dir,
                reset_guide=args.reset_guide,
            )
            proposed_rel = str(proposed.relative_to(target_root))
        else:
            proposed_rel = f".nim-worker-init/{args.rel_path.replace('/', '__')}.proposed"
        print(json.dumps({"status": "preserved_needs_merge", "target": args.rel_path, "proposed": proposed_rel}))
        return 0

    if args.cmd == "append-ignore":
        ig_path = Path(args.file)
        extras = [s.strip() for s in args.extra_secrets.split(",") if s.strip()]
        patterns = [*DEFAULT_IGNORE_PATTERNS, *extras]
        if args.dry_run:
            existing = ig_path.read_text(encoding="utf-8") if ig_path.exists() else ""
            status = "already_applied" if (MARKER_START in existing and MARKER_END in existing) else "would_update"
        else:
            status = append_marker_block(ig_path, patterns)
        print(json.dumps({"status": status, "target": str(ig_path)}))
        return 0

    if args.cmd == "check-whitelist":
        ok, msg = check_test_cmd_whitelist(args.test_cmd, Path(args.repo_root))
        print(json.dumps({"ok": ok, "warning": msg}))
        return 0

    if args.cmd == "check-key":
        status, msg = check_key_permissions()
        print(json.dumps({"status": status, "message": msg}))
        return 0

    if args.cmd == "same-symlink":
        lp = Path(args.link_path)
        exp = Path(os.path.realpath(args.expected_target))
        same = lp.is_symlink() and lp.exists() and Path(os.path.realpath(lp)) == exp
        print("true" if same else "false")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(_cli())
