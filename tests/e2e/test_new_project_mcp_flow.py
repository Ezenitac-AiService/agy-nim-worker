"""E2E & Acceptance test: init-project.sh -> new Spec Kit project -> MCP nim_tdd_green (TDD Red)."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

from nim_worker.mcp_server import nim_tdd_green
from tests.integration.mock_nim_server import MockNimServer, MockNimState

SCRIPT = Path("/Users/dev/DEV/agy-nim-worker/scripts/init-project.sh")
VENV_BIN = Path(sys.executable).parent


def test_e2e_new_project_init_speckit_and_mcp_tdd_green(tmp_path: Path, monkeypatch) -> None:
    proj = tmp_path / "brand_new_app"
    proj.mkdir()
    fake_home = tmp_path / "home"
    fake_home.mkdir()

    env = os.environ.copy()
    env["HOME"] = str(fake_home)
    env["PATH"] = f"{VENV_BIN}:/usr/bin:/bin:/opt/homebrew/bin"

    init_res = subprocess.run(
        [str(SCRIPT), str(proj), "--init-git", "--test-cmd", "pytest -q", "--non-interactive"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert init_res.returncode == 0, init_res.stderr
    assert (proj / "GEMINI.md").exists()
    assert (proj / ".specify" / "memory" / "constitution.md").exists()

    # Frontier writes a failing test [TEST] (Red)
    (proj / "test_greet.py").write_text(
        "from greeter import greet\ndef test_greet():\n    assert greet('agy') == 'hello, agy'\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "test_greet.py"], cwd=proj, check=True, capture_output=True)

    # Pre-commit hook blocks commit while test fails
    hook_env = env.copy()
    hook_env["NIM_PRECOMMIT_TEST_CMD"] = f"{sys.executable} -m pytest -q test_greet.py"
    fail_commit = subprocess.run(["git", "commit", "-m", "red"], cwd=proj, env=hook_env, capture_output=True, text=True)
    assert fail_commit.returncode != 0

    # MCP implementation-only worker (nim_tdd_green) makes test pass against MockNimServer
    state = MockNimState(
        chat_handler=lambda p, c: (
            200,
            {},
            {
                "choices": [{"message": {"content": "```python\ndef greet(name: str) -> str:\n    return f'hello, {name}'\n```\n"}}],
                "usage": {"prompt_tokens": 40, "completion_tokens": 18},
            },
        )
    )
    with MockNimServer(state) as srv:
        monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-e2e-secret")
        monkeypatch.setenv("NIM_BASE_URL", srv.base_url)
        monkeypatch.setenv("NIM_CONFIG_DIR", str(tmp_path / "nim_cfg"))
        monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "nim_state"))
        monkeypatch.setenv("NIM_MODEL", "z-ai/glm-5.3-flash")
        monkeypatch.setenv("NIM_MIN_INTERVAL_SECONDS", "0")
        monkeypatch.setenv("PATH", f"{VENV_BIN}:/usr/bin:/bin:/opt/homebrew/bin")

        import json
        tdd_res = json.loads(
            nim_tdd_green(
                task_spec="Implement greet(name: str) -> str",
                test_files=["test_greet.py"],
                target_file="greeter.py",
                test_command="pytest -q test_greet.py",
                repo_root=str(proj),
            )
        )
        assert tdd_res["ok"] is True
        assert tdd_res["passed"] is True
        assert tdd_res["iterations"] == 1
        assert "new file: greeter.py" in tdd_res["diff_stat"]

    # Now pre-commit hook allows commit
    subprocess.run(["git", "add", "greeter.py"], cwd=proj, check=True, capture_output=True)
    pass_commit = subprocess.run(["git", "commit", "-m", "green"], cwd=proj, env=hook_env, capture_output=True, text=True)
    assert pass_commit.returncode == 0
