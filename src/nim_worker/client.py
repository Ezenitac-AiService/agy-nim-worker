"""OpenAI-compatible NVIDIA NIM HTTP client with slot throttling, retries, and 400 fallback."""

from __future__ import annotations

from dataclasses import dataclass
import json
import random
import socket
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from nim_worker.config import WorkerConfig
from nim_worker.credentials import mask_secrets
from nim_worker.throttle import acquire_call_slot


class NimClientError(RuntimeError):
    """Raised on unrecoverable NIM HTTP/network/payload failure."""

    def __init__(self, message: str, http_status: int | None = None, retries: int = 0) -> None:
        super().__init__(message)
        self.http_status = http_status
        self.retries = retries


@dataclass(frozen=True)
class ChatResult:
    """Normalized chat completion response."""

    content: str
    http_status: int
    retries: int
    prompt_tokens: int | None
    completion_tokens: int | None
    reasoning_fallback: bool = False


def _parse_retry_after(headers: Any) -> float | None:
    if not headers:
        return None
    raw = headers.get("Retry-After")
    if not raw:
        return None
    try:
        val = float(str(raw).strip())
        return max(0.0, val)
    except ValueError:
        return None


def _request_json(
    url: str,
    api_key: str | None,
    method: str,
    payload: dict[str, Any] | None,
    timeout_seconds: float,
) -> tuple[int, dict[str, Any]]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Accept": "application/json",
        "User-Agent": "agy-nim-worker/0.2",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if data is not None:
        headers["Content-Type"] = "application/json"

    req = Request(url=url, data=data, headers=headers, method=method)
    with urlopen(req, timeout=timeout_seconds) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        parsed = json.loads(raw) if raw.strip() else {}
        return int(resp.status), parsed


def list_models(cfg: WorkerConfig, api_key: str | None) -> tuple[list[str], int]:
    """Query GET /v1/models and return model IDs and HTTP status."""
    url = f"{cfg.base_url}/models"
    acquire_call_slot(cfg.state_dir / "throttle.lock", cfg.min_interval_seconds)
    try:
        status, data = _request_json(url, api_key, "GET", None, cfg.timeout_seconds)
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        raise NimClientError(
            mask_secrets(f"GET /models failed with HTTP {exc.code}: {body[:200]}", [api_key]),
            http_status=exc.code,
        ) from exc
    except (URLError, TimeoutError, socket.timeout, json.JSONDecodeError) as exc:
        raise NimClientError(mask_secrets(f"GET /models failed: {exc}", [api_key])) from exc

    items = data.get("data", []) if isinstance(data, dict) else []
    models = [str(item["id"]) for item in items if isinstance(item, dict) and "id" in item]
    return models, status


def chat_completion(
    cfg: WorkerConfig,
    api_key: str | None,
    messages: list[dict[str, str]],
    reasoning_effort: str | None = None,
    enable_thinking: bool | None = None,
    temperature: float = 0.2,
    max_tokens: int = 4096,
) -> ChatResult:
    """Call POST /v1/chat/completions with retry/backoff, max_tokens_cap, and 400 fallback."""
    if not cfg.model:
        raise NimClientError("No NIM model configured")

    effective_max_tokens = (
        min(max_tokens, cfg.max_tokens_cap) if cfg.max_tokens_cap is not None else max_tokens
    )
    url = f"{cfg.base_url}/chat/completions"
    payload: dict[str, Any] = {
        "model": cfg.model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": effective_max_tokens,
        "stream": False,
    }
    if reasoning_effort:
        payload["reasoning_effort"] = reasoning_effort
    if enable_thinking is not None:
        payload["chat_template_kwargs"] = {"enable_thinking": enable_thinking}

    used_reasoning_fallback = False
    retries = 0
    last_status: int | None = None

    while True:
        acquire_call_slot(cfg.state_dir / "throttle.lock", cfg.min_interval_seconds)
        try:
            status, data = _request_json(url, api_key, "POST", payload, cfg.timeout_seconds)
            choices = data.get("choices") if isinstance(data, dict) else None
            if not isinstance(choices, list) or not choices:
                raise NimClientError("NIM response missing choices", http_status=status, retries=retries)
            msg = choices[0].get("message", {}) if isinstance(choices[0], dict) else {}
            content = str(msg.get("content") or "")
            usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
            prompt_tokens = int(usage["prompt_tokens"]) if "prompt_tokens" in usage and usage["prompt_tokens"] is not None else None
            completion_tokens = (
                int(usage["completion_tokens"])
                if "completion_tokens" in usage and usage["completion_tokens"] is not None
                else None
            )
            return ChatResult(
                content=content,
                http_status=status,
                retries=retries,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                reasoning_fallback=used_reasoning_fallback,
            )
        except HTTPError as exc:
            last_status = exc.code
            body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
            if exc.code == 400 and "reasoning_effort" in payload:
                payload.pop("reasoning_effort", None)
                used_reasoning_fallback = True
                continue
            if exc.code == 400 and "chat_template_kwargs" in payload:
                payload.pop("chat_template_kwargs", None)
                used_reasoning_fallback = True
                continue

            if exc.code == 413:
                raise NimClientError(
                    mask_secrets(
                        f"HTTP 413 payload/TPM limit exceeded (effective max_tokens={effective_max_tokens}); "
                        f"reduce context_files or lower profile max_tokens_cap: {body[:160]}",
                        [api_key],
                    ),
                    http_status=413,
                    retries=retries,
                ) from exc

            if exc.code in {429, 500, 502, 503, 504} and retries < cfg.max_http_retries:
                retry_after = _parse_retry_after(exc.headers)
                backoff = min(30.0, (0.5 * (2**retries)) + random.uniform(0.0, 0.25))
                delay = retry_after if retry_after is not None else backoff
                retries += 1
                time.sleep(delay)
                continue

            raise NimClientError(
                mask_secrets(
                    f"POST /chat/completions failed after {retries} retries (HTTP {exc.code}): {body[:200]}",
                    [api_key],
                ),
                http_status=exc.code,
                retries=retries,
            ) from exc
        except (URLError, TimeoutError, socket.timeout, OSError) as exc:
            if retries < cfg.max_http_retries:
                retries += 1
                time.sleep(min(10.0, 0.5 * (2 ** (retries - 1))))
                continue
            raise NimClientError(
                mask_secrets(f"POST /chat/completions network/timeout error after {retries} retries: {exc}", [api_key]),
                http_status=last_status,
                retries=retries,
            ) from exc
        except json.JSONDecodeError as exc:
            raise NimClientError(
                mask_secrets(f"Invalid JSON from NIM /chat/completions: {exc}", [api_key]),
                http_status=last_status,
                retries=retries,
            ) from exc
