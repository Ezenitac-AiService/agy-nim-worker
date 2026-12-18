"""Shared worker_core operations consumed by both MCP server and AGY Skill CLI."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import time
from typing import Any, Literal

from nim_worker.client import NimClientError, chat_completion, list_models
from nim_worker.config import ConfigError, WorkerConfig, load_config
from nim_worker.credentials import load_credentials, mask_secrets
from nim_worker.security import (
    SecurityError,
    resolve_repo_path,
    strip_single_code_fence,
    validate_context_file,
    validate_test_command,
)
from nim_worker.usage_log import UsageRecord, append_usage_record

InterfaceName = Literal["mcp", "skill", "core"]


def _read_text_safe(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _compute_diff_stat(repo_root: Path, target_rel: str, target_abs: Path) -> str:
    line_count = len(_read_text_safe(target_abs).splitlines()) if target_abs.exists() else 0
    if not shutil.which("git"):
        return f"new file: {target_rel} ({line_count} lines)"
    try:
        is_git = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=5.0,
        )
        if is_git.returncode != 0:
            return f"new file: {target_rel} ({line_count} lines)"

        tracked = subprocess.run(
            ["git", "ls-files", "--error-unmatch", target_rel],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=5.0,
        )
        if tracked.returncode != 0:
            return f"new file: {target_rel} ({line_count} lines)"

        diff = subprocess.run(
            ["git", "diff", "--stat", "--", target_rel],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=5.0,
        )
        out = diff.stdout.strip()
        return out or f"no changes: {target_rel}"
    except Exception:
        return f"new file: {target_rel} ({line_count} lines)"


def _run_test_command(argv: list[str], repo_root: Path, timeout_seconds: float) -> tuple[bool, str]:
    import os

    env = os.environ.copy()
    # Prevent stale .pyc caching when tdd-green overwrites a module within the same second.
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    # Ensure repo_root is importable when invoking `pytest` directly in a fresh repo.
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{repo_root}{os.pathsep}{existing_pp}" if existing_pp else str(repo_root)
    try:
        proc = subprocess.run(
            argv,
            cwd=repo_root,
            env=env,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
        )
        combined = "\n".join(part for part in (proc.stdout.strip(), proc.stderr.strip()) if part)
        return proc.returncode == 0, combined
    except subprocess.TimeoutExpired:
        return False, f"Test command timed out after {timeout_seconds}s"
    except OSError as exc:
        return False, f"Failed to execute test command: {exc}"


def _tail_lines(text: str, max_chars: int = 2000) -> str:
    if len(text) <= max_chars:
        return text
    return "...(truncated)...\n" + text[-max_chars:]


def run_status(
    model: str | None = None,
    interface: InterfaceName = "core",
) -> dict[str, Any]:
    """Check endpoint reachability, credential status/permissions, and available models."""
    t0 = time.monotonic()
    try:
        cfg = load_config(model_override=model)
    except ConfigError as exc:
        return {
            "ok": False,
            "endpoint": "",
            "endpoint_reachable": False,
            "auth_configured": False,
            "auth_source": "none",
            "key_file_mode": None,
            "configured_model": None,
            "available_models_count": None,
            "available_models_sample": [],
            "error": str(exc),
        }

    cred, secret = load_credentials(cfg.config_dir)
    if not cred.configured or not secret:
        duration_ms = int((time.monotonic() - t0) * 1000)
        append_usage_record(
            cfg.state_dir,
            UsageRecord(
                interface=interface,
                operation="status",
                model=cfg.model,
                success=False,
                retries=0,
                http_status=None,
                duration_ms=duration_ms,
            ),
        )
        return {
            "ok": False,
            "endpoint": cfg.base_url,
            "endpoint_reachable": False,
            "auth_configured": False,
            "auth_source": cred.source,
            "key_file_mode": cred.key_file_mode,
            "configured_model": cfg.model,
            "available_models_count": None,
            "available_models_sample": [],
            "error": cred.error or "API key not configured",
        }

    try:
        models, http_status = list_models(cfg, secret)
        duration_ms = int((time.monotonic() - t0) * 1000)
        append_usage_record(
            cfg.state_dir,
            UsageRecord(
                interface=interface,
                operation="status",
                model=cfg.model,
                success=True,
                retries=0,
                http_status=http_status,
                duration_ms=duration_ms,
            ),
            secrets=[secret],
        )
        return {
            "ok": True,
            "endpoint": cfg.base_url,
            "endpoint_reachable": True,
            "auth_configured": True,
            "auth_source": cred.source,
            "key_file_mode": cred.key_file_mode,
            "configured_model": cfg.model,
            "available_models_count": len(models),
            "available_models_sample": models[:10],
            "error": None,
        }
    except NimClientError as exc:
        duration_ms = int((time.monotonic() - t0) * 1000)
        append_usage_record(
            cfg.state_dir,
            UsageRecord(
                interface=interface,
                operation="status",
                model=cfg.model,
                success=False,
                retries=exc.retries,
                http_status=exc.http_status,
                duration_ms=duration_ms,
            ),
            secrets=[secret],
        )
        return {
            "ok": False,
            "endpoint": cfg.base_url,
            "endpoint_reachable": False,
            "auth_configured": True,
            "auth_source": cred.source,
            "key_file_mode": cred.key_file_mode,
            "configured_model": cfg.model,
            "available_models_count": None,
            "available_models_sample": [],
            "error": mask_secrets(str(exc), [secret]),
        }


def run_ask(
    prompt: str,
    repo_root: str,
    context_files: list[str] | None = None,
    output_path: str | None = None,
    model: str | None = None,
    reasoning_effort: str | None = None,
    interface: InterfaceName = "core",
) -> dict[str, Any]:
    """Send prompt + safe context_files to NIM, writing response to output_path if specified."""
    t0 = time.monotonic()
    root_path = Path(repo_root)
    try:
        cfg = load_config(model_override=model)
    except ConfigError as exc:
        return _ask_error(None, output_path, str(exc), t0)

    if not cfg.model:
        return _ask_error(
            None,
            output_path,
            "No NIM model configured. Set NIM_MODEL, ~/.config/nim-worker/config.json, or pass model.",
            t0,
        )

    cred, secret = load_credentials(cfg.config_dir)
    if not cred.configured or not secret:
        return _ask_error(cfg.model, output_path, cred.error or "API key not configured", t0)

    try:
        ctx_blocks: list[str] = []
        for rel in context_files or []:
            safe_file = validate_context_file(root_path, rel)
            ctx_blocks.append(f"### File: {rel}\n```\n{_read_text_safe(safe_file)}\n```")

        target_out: Path | None = None
        if output_path:
            target_out = resolve_repo_path(root_path, output_path)
    except SecurityError as exc:
        return _ask_error(cfg.model, output_path, str(exc), t0)

    full_prompt = prompt if not ctx_blocks else f"{prompt}\n\n" + "\n\n".join(ctx_blocks)
    messages = [{"role": "user", "content": full_prompt}]

    try:
        res = chat_completion(cfg, secret, messages=messages, reasoning_effort=reasoning_effort)
        cleaned = strip_single_code_fence(res.content)
        if target_out is not None:
            target_out.parent.mkdir(parents=True, exist_ok=True)
            target_out.write_text(cleaned, encoding="utf-8")

        duration_ms = int((time.monotonic() - t0) * 1000)
        append_usage_record(
            cfg.state_dir,
            UsageRecord(
                interface=interface,
                operation="ask",
                model=cfg.model,
                success=True,
                retries=res.retries,
                http_status=res.http_status,
                duration_ms=duration_ms,
                prompt_tokens=res.prompt_tokens,
                completion_tokens=res.completion_tokens,
            ),
            secrets=[secret],
        )
        return {
            "ok": True,
            "model": cfg.model,
            "output_path": output_path,
            "content": None if target_out is not None else cleaned,
            "summary": (
                f"Wrote {len(cleaned.splitlines())} lines to {output_path}"
                if target_out is not None
                else f"Returned {len(cleaned.splitlines())} lines"
            ),
            "prompt_tokens": res.prompt_tokens,
            "completion_tokens": res.completion_tokens,
            "duration_ms": duration_ms,
            "retries": res.retries,
            "error": None,
        }
    except NimClientError as exc:
        duration_ms = int((time.monotonic() - t0) * 1000)
        append_usage_record(
            cfg.state_dir,
            UsageRecord(
                interface=interface,
                operation="ask",
                model=cfg.model,
                success=False,
                retries=exc.retries,
                http_status=exc.http_status,
                duration_ms=duration_ms,
            ),
            secrets=[secret],
        )
        return _ask_error(cfg.model, output_path, mask_secrets(str(exc), [secret]), t0, retries=exc.retries)


def _ask_error(
    model: str | None,
    output_path: str | None,
    error: str,
    t0: float,
    retries: int = 0,
) -> dict[str, Any]:
    return {
        "ok": False,
        "model": model,
        "output_path": output_path,
        "content": None,
        "summary": "Failed",
        "prompt_tokens": None,
        "completion_tokens": None,
        "duration_ms": int((time.monotonic() - t0) * 1000),
        "retries": retries,
        "error": error,
    }


def run_tdd_green(
    task_spec: str,
    test_files: list[str],
    target_file: str,
    test_command: str,
    repo_root: str,
    context_files: list[str] | None = None,
    max_tokens: int = 4096,
    model: str | None = None,
    reasoning_effort: str | None = None,
    interface: InterfaceName = "core",
) -> dict[str, Any]:
    """Run up to 3 generate -> test -> tail-feedback iterations to make failing tests pass."""
    t0 = time.monotonic()
    if max_tokens <= 0:
        return _tdd_error(None, target_file, "max_tokens must be > 0", t0)
    root_path = Path(repo_root)
    try:
        cfg = load_config(model_override=model)
    except ConfigError as exc:
        return _tdd_error(None, target_file, str(exc), t0)

    if not cfg.model:
        return _tdd_error(
            None,
            target_file,
            "No NIM model configured. Set NIM_MODEL, ~/.config/nim-worker/config.json, or pass model.",
            t0,
        )

    cred, secret = load_credentials(cfg.config_dir)
    if not cred.configured or not secret:
        return _tdd_error(cfg.model, target_file, cred.error or "API key not configured", t0)

    try:
        ctx_blocks: list[str] = []
        for cf in context_files or []:
            safe_cf = validate_context_file(root_path, cf)
            ctx_blocks.append(f"### Context File: {cf}\n```\n{_read_text_safe(safe_cf)}\n```")
        test_blocks: list[str] = []
        for tf in test_files:
            safe_tf = validate_context_file(root_path, tf)
            test_blocks.append(f"### Test File: {tf}\n```\n{_read_text_safe(safe_tf)}\n```")
        target_abs = resolve_repo_path(root_path, target_file)
        cmd_argv = validate_test_command(test_command, root_path)
    except SecurityError as exc:
        return _tdd_error(cfg.model, target_file, str(exc), t0)

    enable_thinking: bool | None = None
    if reasoning_effort == "none":
        enable_thinking = False
    elif reasoning_effort in {"low", "medium", "high"}:
        enable_thinking = True

    total_prompt_tokens = 0
    total_completion_tokens = 0
    total_http_retries = 0
    any_reasoning_fallback = False
    last_error_tail: str | None = None
    passed = False
    iterations = 0

    system_msg = (
        "You are an implementation worker. Output ONLY the complete source code for the target file "
        "to make the provided tests pass. Do not include explanations."
    )
    ctx_section = ("\n\n" + "\n\n".join(ctx_blocks)) if ctx_blocks else ""
    base_user_msg = (
        f"Task Specification:\n{task_spec}\n\n"
        f"Target File: {target_file}{ctx_section}\n\n"
        + "\n\n".join(test_blocks)
    )

    for idx in range(1, cfg.max_tdd_iterations + 1):
        iterations = idx
        if idx == 1:
            user_content = base_user_msg
        else:
            existing = _read_text_safe(target_abs) if target_abs.exists() else ""
            user_content = (
                f"{base_user_msg}\n\n"
                f"Previous Implementation:\n```\n{existing}\n```\n\n"
                f"Test Failure Output (tail):\n```\n{last_error_tail}\n```\n"
                "Fix the implementation so all tests pass."
            )

        try:
            res = chat_completion(
                cfg,
                secret,
                messages=[{"role": "system", "content": system_msg}, {"role": "user", "content": user_content}],
                reasoning_effort=reasoning_effort,
                enable_thinking=enable_thinking,
                max_tokens=max_tokens,
            )
        except NimClientError as exc:
            duration_ms = int((time.monotonic() - t0) * 1000)
            append_usage_record(
                cfg.state_dir,
                UsageRecord(
                    interface=interface,
                    operation="tdd-green",
                    model=cfg.model,
                    success=False,
                    retries=total_http_retries + exc.retries,
                    http_status=exc.http_status,
                    duration_ms=duration_ms,
                    prompt_tokens=total_prompt_tokens,
                    completion_tokens=total_completion_tokens,
                ),
                secrets=[secret],
            )
            return _tdd_error(
                cfg.model,
                target_file,
                mask_secrets(str(exc), [secret]),
                t0,
                iterations=iterations,
                http_retries=total_http_retries + exc.retries,
            )

        total_http_retries += res.retries
        total_prompt_tokens += res.prompt_tokens or 0
        total_completion_tokens += res.completion_tokens or 0
        any_reasoning_fallback = any_reasoning_fallback or res.reasoning_fallback

        cleaned = strip_single_code_fence(res.content)
        target_abs.parent.mkdir(parents=True, exist_ok=True)
        target_abs.write_text(cleaned, encoding="utf-8")

        ok_test, test_out = _run_test_command(cmd_argv, root_path.resolve(), cfg.test_timeout_seconds)
        if ok_test:
            passed = True
            last_error_tail = None
            break
        last_error_tail = _tail_lines(mask_secrets(test_out, [secret]))

    duration_ms = int((time.monotonic() - t0) * 1000)
    diff_stat = _compute_diff_stat(root_path.resolve(), target_file, target_abs)
    append_usage_record(
        cfg.state_dir,
        UsageRecord(
            interface=interface,
            operation="tdd-green",
            model=cfg.model,
            success=passed,
            retries=total_http_retries,
            http_status=200,
            duration_ms=duration_ms,
            prompt_tokens=total_prompt_tokens,
            completion_tokens=total_completion_tokens,
        ),
        secrets=[secret],
    )
    return {
        "ok": True,
        "passed": passed,
        "model": cfg.model,
        "target_file": target_file,
        "iterations": iterations,
        "http_retries": total_http_retries,
        "diff_stat": diff_stat,
        "prompt_tokens": total_prompt_tokens,
        "completion_tokens": total_completion_tokens,
        "duration_ms": duration_ms,
        "reasoning_fallback": any_reasoning_fallback,
        "last_error_tail": last_error_tail,
        "error": None,
    }


def _tdd_error(
    model: str | None,
    target_file: str,
    error: str,
    t0: float,
    iterations: int = 0,
    http_retries: int = 0,
) -> dict[str, Any]:
    return {
        "ok": False,
        "passed": False,
        "model": model,
        "target_file": target_file,
        "iterations": iterations,
        "http_retries": http_retries,
        "diff_stat": "",
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "duration_ms": int((time.monotonic() - t0) * 1000),
        "reasoning_fallback": False,
        "last_error_tail": None,
        "error": error,
    }
