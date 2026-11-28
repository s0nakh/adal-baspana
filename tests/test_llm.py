import pytest

from adal.llm import LlmConfig, LlmUnavailable, chat


def test_no_key_raises_unavailable_without_network():
    def boom(*args):
        raise AssertionError("transport must not be called without a key")

    with pytest.raises(LlmUnavailable):
        chat(LlmConfig(api_key=None), [{"role": "user", "content": "x"}], transport=boom)


def test_sends_bearer_key_and_returns_content():
    seen = {}

    def fake(url, headers, payload, timeout):
        seen.update(url=url, auth=headers["Authorization"], model=payload["model"])
        return {"choices": [{"message": {"content": "ответ"}}]}

    out = chat(LlmConfig(api_key="k"), [{"role": "user", "content": "x"}], transport=fake)
    assert out == "ответ"
    assert seen["auth"] == "Bearer k" and seen["model"] == "kazllm"


def test_malformed_response_is_unavailable():
    with pytest.raises(LlmUnavailable):
        chat(LlmConfig(api_key="k"), [], transport=lambda *a: {"oops": 1})
