"""Integration tests for worker_core.run_ask (TDD Red)."""

from __future__ import annotations

from pathlib import Path
import pytest

from nim_worker.core import run_ask
from tests.integration.mock_nim_server import MockNimServer, MockNimState


def test_ask_writes_output_file_and_strips_fence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "src_a.py").write_text("x = 1\n", encoding="utf-8")

    state = MockNimState(
        chat_handler=lambda p, c: (
            200,
            {},
            {
                "choices": [{"message": {"content": "```python\ndef hello():\n    return 'hi'\n```\n"}}],
                "usage": {"prompt_tokens": 20, "completion_tokens": 10},
            },
        )
    )
    with MockNimServer(state) as srv:
        monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-ask-key")
        monkeypatch.setenv("NIM_CONFIG_DIR", str(tmp_path / "cfg"))
        monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "state"))
        monkeypatch.setenv("NIM_BASE_URL", srv.base_url)
        monkeypatch.setenv("NIM_MODEL", "z-ai/glm-5.3-flash")
        monkeypatch.setenv("NIM_MIN_INTERVAL_SECONDS", "0")

        res = run_ask(
            prompt="Write hello()",
            repo_root=str(repo),
            context_files=["src_a.py"],
            output_path="out/hello.py",
            interface="core",
        )
        assert res["ok"] is True
        assert res["content"] is None
        assert res["output_path"] == "out/hello.py"
        assert (repo / "out" / "hello.py").read_text(encoding="utf-8") == "def hello():\n    return 'hi'\n"
        assert res["prompt_tokens"] == 20
        assert res["completion_tokens"] == 10


def test_ask_returns_content_when_output_path_omitted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    with MockNimServer() as srv:
        monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-ask-key")
        monkeypatch.setenv("NIM_CONFIG_DIR", str(tmp_path / "cfg"))
        monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "state"))
        monkeypatch.setenv("NIM_BASE_URL", srv.base_url)
        monkeypatch.setenv("NIM_MODEL", "z-ai/glm-5.3-flash")
        monkeypatch.setenv("NIM_MIN_INTERVAL_SECONDS", "0")

        res = run_ask(prompt="Say ok", repo_root=str(repo), interface="core")
        assert res["ok"] is True
        assert res["content"] == "mock ok"


def test_ask_rejects_unset_model_and_sensitive_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".env.local").write_text("SECRET=1", encoding="utf-8")

    with MockNimServer() as srv:
        monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-ask-key")
        monkeypatch.setenv("NIM_CONFIG_DIR", str(tmp_path / "cfg"))
        monkeypatch.setenv("NIM_STATE_DIR", str(tmp_path / "state"))
        monkeypatch.setenv("NIM_BASE_URL", srv.base_url)
        monkeypatch.delenv("NIM_MODEL", raising=False)
        monkeypatch.setenv("NIM_MIN_INTERVAL_SECONDS", "0")

        res_no_model = run_ask(prompt="hi", repo_root=str(repo), interface="core")
        assert res_no_model["ok"] is False
        assert "model" in (res_no_model["error"] or "").lower()
        assert len(srv.state.requests) == 0

        res_sensitive = run_ask(
            prompt="hi",
            repo_root=str(repo),
            context_files=[".env.local"],
            model="z-ai/glm-5.3-flash",
            interface="core",
        )
        assert res_sensitive["ok"] is False
        assert len(srv.state.requests) == 0
