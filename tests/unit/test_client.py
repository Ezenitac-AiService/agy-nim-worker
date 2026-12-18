"""Unit tests for OpenAI-compatible NIM HTTP client (TDD Red)."""

from __future__ import annotations

from pathlib import Path
import pytest

from nim_worker.client import NimClientError, chat_completion, list_models
from nim_worker.config import WorkerConfig
from tests.integration.mock_nim_server import MockNimServer, MockNimState


def _cfg(base_url: str, tmp_path: Path, **kw: object) -> WorkerConfig:
    return WorkerConfig(
        base_url=base_url,
        model="z-ai/glm-5.3-flash",
        min_interval_seconds=0.0,
        config_dir=tmp_path / "cfg",
        state_dir=tmp_path / "state",
        **kw,  # type: ignore[arg-type]
    )


def test_list_models_success(tmp_path: Path) -> None:
    with MockNimServer() as srv:
        models, status = list_models(_cfg(srv.base_url, tmp_path), "nvapi-secret-key")
        assert status == 200
        assert "z-ai/glm-5.3-flash" in models


def test_429_respects_retry_after_and_succeeds(tmp_path: Path) -> None:
    def handler(payload: dict, count: int):
        if count == 1:
            return 429, {"Retry-After": "0.05"}, {"error": {"message": "rate limited"}}
        return 200, {}, {
            "choices": [{"message": {"content": "recovered"}}],
            "usage": {"prompt_tokens": 12, "completion_tokens": 4},
        }

    state = MockNimState(chat_handler=handler)
    with MockNimServer(state) as srv:
        res = chat_completion(
            _cfg(srv.base_url, tmp_path),
            "nvapi-secret-key",
            messages=[{"role": "user", "content": "hi"}],
        )
        assert res.content == "recovered"
        assert res.retries == 1
        assert res.http_status == 200


def test_429_exceeds_max_retries_raises_masked_error(tmp_path: Path) -> None:
    secret = "nvapi-super-secret-xyz"
    state = MockNimState(chat_handler=lambda p, c: (429, {"Retry-After": "0.01"}, {"error": {"message": f"bad {secret}"}}))
    with MockNimServer(state) as srv:
        with pytest.raises(NimClientError) as exc_info:
            chat_completion(
                _cfg(srv.base_url, tmp_path, max_http_retries=2),
                secret,
                messages=[{"role": "user", "content": "hi"}],
            )
        msg = str(exc_info.value)
        assert "429" in msg
        assert secret not in msg


def test_400_reasoning_effort_auto_fallback(tmp_path: Path) -> None:
    state = MockNimState(reject_reasoning_effort=True)
    with MockNimServer(state) as srv:
        res = chat_completion(
            _cfg(srv.base_url, tmp_path),
            "nvapi-secret-key",
            messages=[{"role": "user", "content": "hi"}],
            reasoning_effort="high",
        )
        assert res.content == "mock ok"
        assert len(state.requests) == 2
        assert "reasoning_effort" in state.requests[0]
        assert "reasoning_effort" not in state.requests[1]
        assert "chat_template_kwargs" not in state.requests[1]


def test_timeout_enforced(tmp_path: Path) -> None:
    state = MockNimState(delay_seconds=0.3)
    with MockNimServer(state) as srv:
        with pytest.raises(NimClientError):
            chat_completion(
                _cfg(srv.base_url, tmp_path, timeout_seconds=0.05, max_http_retries=0),
                "nvapi-secret-key",
                messages=[{"role": "user", "content": "hi"}],
            )


def test_handles_missing_usage_in_response(tmp_path: Path) -> None:
    state = MockNimState(chat_handler=lambda p, c: (200, {}, {"choices": [{"message": {"content": "no usage"}}]}))
    with MockNimServer(state) as srv:
        res = chat_completion(
            _cfg(srv.base_url, tmp_path),
            "nvapi-secret-key",
            messages=[{"role": "user", "content": "hi"}],
        )
        assert res.content == "no usage"
        assert res.prompt_tokens is None
        assert res.completion_tokens is None


def test_two_stage_400_fallback_preserves_enable_thinking_when_only_reasoning_effort_rejected(tmp_path: Path) -> None:
    def handler(payload: dict, count: int):
        if "reasoning_effort" in payload:
            return 400, {}, {"error": {"message": "reasoning_effort unsupported"}}
        return 200, {}, {"choices": [{"message": {"content": "kept thinking"}}]}

    state = MockNimState(chat_handler=handler)
    with MockNimServer(state) as srv:
        res = chat_completion(
            _cfg(srv.base_url, tmp_path),
            "nvapi-secret-key",
            messages=[{"role": "user", "content": "hi"}],
            reasoning_effort="high",
            enable_thinking=True,
        )
        assert res.content == "kept thinking"
        assert res.reasoning_fallback is True
        assert len(state.requests) == 2
        assert "reasoning_effort" not in state.requests[1]
        assert state.requests[1]["chat_template_kwargs"] == {"enable_thinking": True}
