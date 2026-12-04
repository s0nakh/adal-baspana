"""Thin client for the Alem Plus OpenAI-compatible chat endpoint (KazLLM / AlemLLM).

The key is read from the environment (ALEM_API_KEY), never from code. Without a key the
caller gets LlmUnavailable and falls back to the rule-based path, so the demo runs keyless.
"""
import json
import os
import time
import urllib.error
import urllib.request

from collections.abc import Callable
from dataclasses import dataclass

from adal.privacy import mask_messages

DEFAULT_URL = "https://llm.alem.ai/v1/chat/completions"
DEFAULT_MODEL = "kazllm"
DEFAULT_TIMEOUT_S = 60

Transport = Callable[[str, dict, dict, int], dict]


class LlmUnavailable(Exception):
    """No key configured, or the service did not answer usefully."""


class LlmBusy(LlmUnavailable):
    """Rate limit or temporary server error: worth retrying."""


@dataclass(frozen=True)
class LlmConfig:
    api_key: str | None
    url: str = DEFAULT_URL
    model: str = DEFAULT_MODEL
    timeout_s: int = DEFAULT_TIMEOUT_S

    @classmethod
    def from_env(cls) -> "LlmConfig":
        """ALEM_API_KEY/ALEM_MODEL if set; else the AlemLLM chat key (ALEM_CHAT_API_KEY, model alemllm); else the KazLLM key."""
        url = os.environ.get("ALEM_URL", DEFAULT_URL)
        if os.environ.get("ALEM_API_KEY"):
            return cls(api_key=os.environ["ALEM_API_KEY"], url=url, model=os.environ.get("ALEM_MODEL", DEFAULT_MODEL))
        if os.environ.get("ALEM_CHAT_API_KEY"):
            return cls(api_key=os.environ["ALEM_CHAT_API_KEY"], url=url, model=os.environ.get("ALEM_CHAT_MODEL", "alemllm"))
        return cls(api_key=os.environ.get("KAZLLM_API_KEY") or None, url=url, model=DEFAULT_MODEL)


def _http_post(url: str, headers: dict, payload: dict, timeout_s: int) -> dict:
    request = urllib.request.Request(
        url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 429 or error.code >= 500:
            raise LlmBusy(f"http {error.code}") from error
        raise LlmUnavailable(f"http {error.code}") from error
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise LlmUnavailable(f"request failed: {type(error).__name__}") from error


def chat(
    config: LlmConfig,
    messages: list[dict],
    *,
    temperature: float = 0.0,
    transport: Transport = _http_post,
    retries: int = 5,
    sleep: Callable[[float], None] = time.sleep,
) -> str:
    if not config.api_key:
        raise LlmUnavailable("ALEM_API_KEY is not set")
    headers = {"Authorization": f"Bearer {config.api_key}", "Content-Type": "application/json"}
    payload = {"model": config.model, "messages": mask_messages(messages), "temperature": temperature}   # no personal data leaves
    for attempt in range(retries + 1):
        try:
            body = transport(config.url, headers, payload, config.timeout_s)
            break
        except LlmBusy:
            if attempt == retries:
                raise
            sleep(min(30.0, 2.0 * 2**attempt))
    try:
        return body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise LlmUnavailable("unexpected response shape") from error
