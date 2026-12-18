"""Contract tests verifying MCP server tools and Skill CLI parity (TDD Red)."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

from nim_worker.mcp_server import nim_ask, nim_status, nim_tdd_green
from tests.integration.mock_nim_server import MockNimServer


SKILL_CLI = Path("/Users/dev/DEV/agy-nim-worker/.agents/skills/nim-worker/scripts/nim_worker.py")


def _run_skill(args: list[str], env: dict[str, str]) -> dict:
    proc = subprocess.run(
        [sys.executable, str(SKILL_CLI), *args],
        capture_output=True,
        text=True,
        env=env,
        timeout=15.0,
    )
    assert proc.returncode == 0, f"Skill CLI failed: {proc.stderr}"
    return json.loads(proc.stdout)


def test_mcp_and_skill_status_ask_tdd_parity(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".env.secret").write_text("KEY=1", encoding="utf-8")
    (repo / "test_one.py").write_text("from m import f\ndef test_f(): assert f() == 1\n", encoding="utf-8")
    cfg_dir = tmp_path / "cfg"
    state_dir = tmp_path / "state"

    with MockNimServer() as srv:
        env = os.environ.copy()
        env["NVIDIA_API_KEY"] = "nvapi-parity-secret"
        env["NIM_BASE_URL"] = srv.base_url
        env["NIM_CONFIG_DIR"] = str(cfg_dir)
        env["NIM_STATE_DIR"] = str(state_dir)
        env["NIM_MODEL"] = "z-ai/glm-5.3-flash"
        env["NIM_MIN_INTERVAL_SECONDS"] = "0"
        env["PATH"] = f"{Path(sys.executable).parent}:{Path('/usr/bin')}:{Path('/bin')}"

        for k, v in env.items():
            monkeypatch.setenv(k, v)

        # 1. status parity
        mcp_s = json.loads(nim_status())
        cli_s = _run_skill(["status"], env)
        assert set(mcp_s.keys()) == set(cli_s.keys())
        assert mcp_s["ok"] == cli_s["ok"] is True
        assert mcp_s["available_models_count"] == cli_s["available_models_count"]

        # 2. sensitive file block parity
        mcp_blk = json.loads(nim_ask(prompt="read", repo_root=str(repo), context_files=[".env.secret"]))
        cli_blk = _run_skill(["ask", "--prompt", "read", "--repo-root", str(repo), "--context-file", ".env.secret"], env)
        assert set(mcp_blk.keys()) == set(cli_blk.keys())
        assert mcp_blk["ok"] == cli_blk["ok"] is False

        # 3. tdd-green parity (keys & schema)
        mcp_tdd = json.loads(
            nim_tdd_green(
                task_spec="return 1",
                test_files=["test_one.py"],
                target_file="m.py",
                test_command="pytest -q test_one.py",
                repo_root=str(repo),
                context_files=["test_one.py"],
                max_tokens=4096,
            )
        )
        cli_tdd = _run_skill(
            [
                "tdd-green",
                "--task-spec",
                "return 1",
                "--test-file",
                "test_one.py",
                "--target-file",
                "m.py",
                "--test-command",
                "pytest -q test_one.py",
                "--repo-root",
                str(repo),
                "--context-file",
                "test_one.py",
                "--max-tokens",
                "4096",
            ],
            env,
        )
        assert set(mcp_tdd.keys()) == set(cli_tdd.keys())

        # 4. usage.jsonl contains both mcp and skill records with identical schema and no secret
        usage_lines = (state_dir / "usage.jsonl").read_text(encoding="utf-8").splitlines()
        records = [json.loads(line) for line in usage_lines]
        interfaces = {r["interface"] for r in records}
        assert "mcp" in interfaces and "skill" in interfaces
        assert all(set(r.keys()) == set(records[0].keys()) for r in records)
        assert "nvapi-parity-secret" not in "\n".join(usage_lines)


def test_mcp_stdio_handshake_has_no_stdout_pollution(tmp_path: Path) -> None:
    env = os.environ.copy()
    env["NIM_CONFIG_DIR"] = str(tmp_path / "cfg")
    env["NIM_STATE_DIR"] = str(tmp_path / "state")
    init_req = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "pytest", "version": "1.0"},
            },
        }
    ) + "\n"
    proc = subprocess.run(
        [sys.executable, "-m", "nim_worker.mcp_server"],
        input=init_req,
        capture_output=True,
        text=True,
        env=env,
        timeout=5.0,
    )
    assert proc.stdout.strip(), "Expected JSON-RPC initialize response on stdout"
    first_line = proc.stdout.strip().splitlines()[0]
    parsed = json.loads(first_line)
    assert parsed.get("id") == 1
