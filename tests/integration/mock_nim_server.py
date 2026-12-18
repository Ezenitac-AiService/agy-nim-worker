"""Offline mock HTTP/HTTPS server simulating NVIDIA NIM OpenAI-compatible endpoints."""

from __future__ import annotations

from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time
from typing import Any, Callable


@dataclass
class MockNimState:
    models: list[str] = field(default_factory=lambda: ["z-ai/glm-5.3-flash", "nvidia/nemotron-3-ultra-550b-a55b", "qwen/qwen4-35b-a3b"])
    chat_handler: Callable[[dict[str, Any], int], tuple[int, dict[str, str], Any]] | None = None
    models_status: int = 200
    requests: list[dict[str, Any]] = field(default_factory=list)
    request_times: list[float] = field(default_factory=list)
    chat_call_count: int = 0
    reject_reasoning_effort: bool = False
    delay_seconds: float = 0.0


class MockNimServer:
    """Context-managed local ThreadingHTTPServer for offline NIM verification."""

    def __init__(self, state: MockNimState | None = None) -> None:
        self.state = state or MockNimState()
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def base_url(self) -> str:
        assert self._server is not None
        host, port = self._server.server_address[:2]
        return f"http://{host}:{port}/v1"

    def __enter__(self) -> "MockNimServer":
        state = self.state

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def _send(self, status: int, payload: Any, headers: dict[str, str] | None = None) -> None:
                body = payload if isinstance(payload, bytes) else (
                    payload.encode("utf-8") if isinstance(payload, str) else json.dumps(payload).encode("utf-8")
                )
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                if headers:
                    for k, v in headers.items():
                        self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self) -> None:
                if state.delay_seconds > 0:
                    time.sleep(state.delay_seconds)
                if self.path == "/v1/models":
                    if state.models_status != 200:
                        self._send(state.models_status, {"error": {"message": "models error"}})
                        return
                    self._send(200, {"object": "list", "data": [{"id": m, "object": "model"} for m in state.models]})
                    return
                self._send(404, {"error": "not found"})

            def do_POST(self) -> None:
                if state.delay_seconds > 0:
                    time.sleep(state.delay_seconds)
                length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(length).decode("utf-8")
                payload = json.loads(raw_body) if raw_body else {}
                state.requests.append(payload)
                state.request_times.append(time.monotonic())

                if self.path == "/v1/chat/completions":
                    state.chat_call_count += 1
                    if state.reject_reasoning_effort and (
                        "reasoning_effort" in payload or "chat_template_kwargs" in payload
                    ):
                        self._send(400, {"error": {"message": "Unsupported parameter: reasoning_effort"}})
                        return

                    if state.chat_handler is not None:
                        status, extra_headers, resp_body = state.chat_handler(payload, state.chat_call_count)
                        self._send(status, resp_body, extra_headers)
                        return

                    self._send(
                        200,
                        {
                            "id": "chatcmpl-mock",
                            "choices": [{"index": 0, "message": {"role": "assistant", "content": "mock ok"}}],
                            "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                        },
                    )
                    return
                self._send(404, {"error": "not found"})

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
