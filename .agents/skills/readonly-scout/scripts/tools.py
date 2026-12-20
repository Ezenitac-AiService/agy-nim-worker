"""Stdlib-only read-only tools (glob, rg, read_lines) and log_extract for readonly-scout."""

from __future__ import annotations

import fnmatch
import os
import re
import shutil
import subprocess
from pathlib import Path

from security import (
    DEFAULT_EXCLUDED_DIRS,
    SENSITIVE_GLOBS,
    ScoutSecurityError,
    is_sensitive_filename,
    resolve_repo_path,
)

MAX_GLOB_PATHS = 150
MAX_GLOB_BYTES = 8 * 1024
MAX_RG_LINES = 80
MAX_RG_BYTES = 12 * 1024
MAX_READ_LINES = 200
MAX_READ_BYTES = 12 * 1024
MAX_LOG_BYTES = 14 * 1024

_ERROR_ANCHOR_RE = re.compile(
    r"(Traceback \(most recent call last\)|AssertionError|SyntaxError|ModuleNotFoundError|"
    r"TypeError|ValueError|RuntimeError|\bERROR\b|\bFATAL\b|\bFAIL\b|panic:|error\[E|BUILD FAILED)"
)
_TS_NORM_RE = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}[.,\d]*|0x[0-9a-fA-F]+")


def _truncate_utf8(text: str, max_bytes: int) -> tuple[str, bool]:
    raw = text.encode("utf-8", errors="replace")
    if len(raw) <= max_bytes:
        return text, False
    return raw[:max_bytes].decode("utf-8", errors="ignore") + "\n...[truncated]", True


def tool_glob(repo_root: Path, pattern: str, subpath: str = ".") -> dict:
    """List matching relative file paths inside repo_root excluding sensitive/noise paths."""
    if not pattern or pattern.startswith("-") or "\x00" in pattern:
        return {"tool": "glob", "output": "BLOCKED: invalid pattern", "bytes": 0, "blocked": True}
    try:
        base = resolve_repo_path(repo_root, subpath)
    except ScoutSecurityError as exc:
        return {"tool": "glob", "output": f"BLOCKED: {exc}", "bytes": 0, "blocked": True}

    root_real = repo_root.resolve()
    matches: list[str] = []
    truncated = False
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        dirnames[:] = [d for d in sorted(dirnames) if d not in DEFAULT_EXCLUDED_DIRS]
        for fname in sorted(filenames):
            if is_sensitive_filename(fname):
                continue
            full = Path(dirpath) / fname
            if full.is_symlink():
                continue
            rel = str(full.resolve().relative_to(root_real))
            if fnmatch.fnmatch(fname, pattern) or fnmatch.fnmatch(rel, pattern):
                matches.append(rel)
                if len(matches) >= MAX_GLOB_PATHS:
                    truncated = True
                    break
        if truncated:
            break

    body = "\n".join(matches)
    if truncated:
        body += f"\n...[truncated at {MAX_GLOB_PATHS} paths]"
    body, byte_trunc = _truncate_utf8(body, MAX_GLOB_BYTES)
    return {
        "tool": "glob",
        "output": body or "(no matches)",
        "bytes": len(body.encode("utf-8")),
        "blocked": False,
        "truncated": truncated or byte_trunc,
    }


def tool_rg(
    repo_root: Path,
    pattern: str,
    subpath: str = ".",
    file_glob: str = "",
    ignore_case: bool = False,
    context_lines: int = 1,
    timeout_sec: float = 10.0,
) -> dict:
    """Run ripgrep safely with shell=False, --no-config, flag-injection guards, and fixed exclusions."""
    if not pattern or "\x00" in pattern:
        return {"tool": "rg", "output": "BLOCKED: invalid pattern", "bytes": 0, "blocked": True}
    if subpath.startswith("-") or "\x00" in subpath:
        return {"tool": "rg", "output": "BLOCKED: subpath flag injection rejected", "bytes": 0, "blocked": True}
    if file_glob and (file_glob.startswith("-") or any(ord(ch) < 32 for ch in file_glob)):
        return {"tool": "rg", "output": "BLOCKED: file_glob flag injection rejected", "bytes": 0, "blocked": True}
    try:
        target = resolve_repo_path(repo_root, subpath)
    except ScoutSecurityError as exc:
        return {"tool": "rg", "output": f"BLOCKED: {exc}", "bytes": 0, "blocked": True}

    rg_bin = shutil.which("rg")
    if not rg_bin:
        return _tool_rg_stdlib_fallback(
            repo_root=repo_root,
            target=target,
            pattern=pattern,
            file_glob=file_glob,
            ignore_case=ignore_case,
            context_lines=context_lines,
            timeout_sec=timeout_sec,
        )

    ctx = max(0, min(int(context_lines), 3))
    argv = [
        rg_bin,
        "--no-config",
        "--color=never",
        "--line-number",
        "--no-heading",
        "--max-count", "20",
        "--max-filesize", "512K",
        "--max-columns", "250",
        "-C", str(ctx),
    ]
    if ignore_case:
        argv.append("-i")
    for excl in sorted(DEFAULT_EXCLUDED_DIRS):
        argv.extend(["--glob", f"!{excl}/**"])
    for pat in SENSITIVE_GLOBS:
        argv.extend(["--glob", f"!{pat}"])
    if file_glob:
        argv.extend(["--glob", file_glob])
    argv.extend(["--", pattern, str(target)])

    try:
        proc = subprocess.run(
            argv,
            cwd=repo_root.resolve(),
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(1.0, timeout_sec),
        )
    except subprocess.TimeoutExpired:
        return {"tool": "rg", "output": "TOOL_TIMEOUT", "bytes": 12, "blocked": True}

    root_prefix = str(repo_root.resolve()) + os.sep
    lines = [ln.replace(root_prefix, "") for ln in proc.stdout.splitlines()]
    truncated = len(lines) > MAX_RG_LINES
    out = "\n".join(lines[:MAX_RG_LINES])
    out, byte_trunc = _truncate_utf8(out, MAX_RG_BYTES)
    return {
        "tool": "rg",
        "output": out or "(no matches)",
        "bytes": len(out.encode("utf-8")),
        "blocked": False,
        "truncated": truncated or byte_trunc,
    }


def _tool_rg_stdlib_fallback(
    *,
    repo_root: Path,
    target: Path,
    pattern: str,
    file_glob: str,
    ignore_case: bool,
    context_lines: int,
    timeout_sec: float,
) -> dict:
    """Bounded stdlib regex fallback when ripgrep binary is not installed."""
    import time

    flags = re.IGNORECASE if ignore_case else 0
    try:
        rx = re.compile(pattern, flags)
    except re.error as exc:
        return {"tool": "rg", "output": f"BLOCKED: invalid regex ({exc})", "bytes": 0, "blocked": True}

    ctx = max(0, min(int(context_lines), 3))
    deadline = time.monotonic() + max(1.0, timeout_sec)
    root_real = repo_root.resolve()
    out_lines: list[str] = []
    truncated = False

    candidates: list[Path]
    if target.is_file():
        candidates = [target]
    else:
        candidates = []
        for dirpath, dirnames, filenames in os.walk(target, followlinks=False):
            dirnames[:] = [d for d in sorted(dirnames) if d not in DEFAULT_EXCLUDED_DIRS]
            for fname in sorted(filenames):
                if is_sensitive_filename(fname):
                    continue
                if file_glob and not fnmatch.fnmatch(fname, file_glob):
                    continue
                fp = Path(dirpath) / fname
                if not fp.is_symlink():
                    candidates.append(fp)

    for fp in candidates:
        if time.monotonic() >= deadline:
            return {"tool": "rg", "output": "TOOL_TIMEOUT", "bytes": 12, "blocked": True}
        if is_sensitive_filename(fp.name):
            continue
        try:
            if fp.stat().st_size > 512 * 1024:
                continue
            raw = fp.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw[:4096]:
            continue
        lines = raw.decode("utf-8", errors="replace").splitlines()
        rel = str(fp.resolve().relative_to(root_real))
        hits_in_file = 0
        matched_idx: set[int] = set()
        for i, ln in enumerate(lines):
            if rx.search(ln):
                hits_in_file += 1
                matched_idx.update(range(max(0, i - ctx), min(len(lines), i + ctx + 1)))
                if hits_in_file >= 20:
                    break
        for i in sorted(matched_idx):
            out_lines.append(f"{rel}:{i + 1}:{lines[i][:250]}")
            if len(out_lines) >= MAX_RG_LINES:
                truncated = True
                break
        if truncated:
            break

    out, byte_trunc = _truncate_utf8("\n".join(out_lines), MAX_RG_BYTES)
    return {
        "tool": "rg",
        "output": out or "(no matches)",
        "bytes": len(out.encode("utf-8")),
        "blocked": False,
        "truncated": truncated or byte_trunc,
    }


def tool_read_lines(repo_root: Path, path: str, start_line: int, end_line: int) -> dict:
    """Read up to 200 lines (1-based) of a regular UTF-8 text file inside repo_root."""
    if is_sensitive_filename(path):
        return {"tool": "read_lines", "output": "BLOCKED: sensitive file", "bytes": 0, "blocked": True}
    try:
        target = resolve_repo_path(repo_root, path)
    except ScoutSecurityError as exc:
        return {"tool": "read_lines", "output": f"BLOCKED: {exc}", "bytes": 0, "blocked": True}
    if not target.is_file():
        return {"tool": "read_lines", "output": "BLOCKED: not a regular file", "bytes": 0, "blocked": True}

    raw = target.read_bytes()
    if b"\x00" in raw[:4096]:
        return {"tool": "read_lines", "output": "BLOCKED: binary file", "bytes": 0, "blocked": True}

    text = raw.decode("utf-8", errors="replace")
    all_lines = text.splitlines()
    s = max(1, int(start_line))
    e = min(len(all_lines), s + MAX_READ_LINES - 1, max(s, int(end_line)))
    numbered = [f"{i}: {all_lines[i - 1]}" for i in range(s, e + 1)]
    out, byte_trunc = _truncate_utf8("\n".join(numbered), MAX_READ_BYTES)
    return {
        "tool": "read_lines",
        "output": out,
        "bytes": len(out.encode("utf-8")),
        "blocked": False,
        "truncated": byte_trunc or (int(end_line) - s + 1 > MAX_READ_LINES),
    }


def log_extract(raw_log: str) -> str:
    """Compress failure logs via repeat collapse + error-anchor ±2 context + head/tail merge."""
    lines = raw_log.splitlines()
    if not lines:
        return "(empty log)"

    # 1. Collapse >= 3 consecutive identical (or timestamp-normalized similar) lines
    collapsed: list[str] = []
    idx = 0
    while idx < len(lines):
        norm = _TS_NORM_RE.sub("<TS>", lines[idx])
        end = idx + 1
        while end < len(lines) and _TS_NORM_RE.sub("<TS>", lines[end]) == norm:
            end += 1
        run = end - idx
        if run >= 3:
            collapsed.append(lines[idx])
            collapsed.append(f"[... {run - 1}회 반복 생략 ...]")
        else:
            collapsed.extend(lines[idx:end])
        idx = end

    # 2. Pick header (15 lines), error-anchor ±2 windows, and tail (30 lines)
    keep: set[int] = set(range(min(15, len(collapsed))))
    tail_start = max(0, len(collapsed) - 30)
    keep.update(range(tail_start, len(collapsed)))
    for i, ln in enumerate(collapsed):
        if _ERROR_ANCHOR_RE.search(ln):
            keep.update(range(max(0, i - 2), min(len(collapsed), i + 3)))

    selected: list[str] = []
    prev = -2
    for i in sorted(keep):
        if i > prev + 1:
            selected.append("...")
        selected.append(f"{i + 1}: {collapsed[i]}")
        prev = i

    out, _ = _truncate_utf8("\n".join(selected), MAX_LOG_BYTES)
    return out
