import json

import httpx
import pytest

from app.services.ai_engine.config import Settings
from app.services.ai_engine.errors import LLMOutputError, LLMUnavailableError
from app.services.ai_engine.llm import OpenAICompatibleProvider, build_provider
from app.services.ai_engine.llm.fake import NullProvider
from app.services.ai_engine.llm.json_utils import extract_json_object


def make(handler, **kw):
    return OpenAICompatibleProvider("https://example.test/v1", "m", "SECRET-KEY", backoff_seconds=0, client=httpx.Client(transport=httpx.MockTransport(handler)), **kw)


def ok(content):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def test_success_and_auth_header():
    seen = {}

    def handler(req):
        seen["auth"] = req.headers["authorization"]
        seen["url"] = str(req.url)
        seen["body"] = json.loads(req.content)
        return ok('{"a": 1}')

    assert make(handler).complete_json("sys", "usr") == {"a": 1}
    assert seen["auth"] == "Bearer SECRET-KEY" and seen["url"].endswith("/chat/completions")
    assert seen["body"]["messages"][0]["role"] == "system"


def test_json_inside_code_fence():
    assert make(lambda r: ok('```json\n{"a": 2}\n```')).complete_json("s", "u") == {"a": 2}


def test_garbage_output_raises_output_error():
    with pytest.raises(LLMOutputError):
        make(lambda r: ok("sorry I cannot")).complete_json("s", "u")


def test_rate_limit_retries_then_unavailable():
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(429, json={"error": "rate"})

    with pytest.raises(LLMUnavailableError):
        make(handler, max_retries=2).complete_json("s", "u")
    assert len(calls) == 3


def test_retry_then_success():
    state = {"n": 0}

    def handler(req):
        state["n"] += 1
        return httpx.Response(503) if state["n"] == 1 else ok('{"ok": true}')

    assert make(handler, max_retries=2).complete_json("s", "u") == {"ok": True}


def test_network_error_is_unavailable():
    def handler(req):
        raise httpx.ConnectError("boom")

    with pytest.raises(LLMUnavailableError):
        make(handler, max_retries=0).complete_json("s", "u")


def test_key_never_in_error_message():
    with pytest.raises(LLMUnavailableError) as exc:
        make(lambda r: httpx.Response(401, text="bad key"), max_retries=0).complete_json("s", "u")
    assert "SECRET-KEY" not in str(exc.value)


def test_extract_json_object_edge_cases():
    assert extract_json_object('blah {"x": [1,2]} trailing') == {"x": [1, 2]}
    with pytest.raises(LLMOutputError):
        extract_json_object("[1,2]")


def test_settings_and_factory():
    assert isinstance(build_provider(Settings.from_env({})), NullProvider)
    assert isinstance(build_provider(Settings.from_env({"LLM_PROVIDER": "none"})), NullProvider)
    # groq without key -> template mode, not a crash
    assert isinstance(build_provider(Settings.from_env({"LLM_PROVIDER": "groq"})), NullProvider)
    s = Settings.from_env({"LLM_PROVIDER": "groq", "LLM_API_KEY": "k"})
    assert s.llm_enabled and "groq" in s.base_url
    assert type(build_provider(s)).__name__ == "OpenAICompatibleProvider"
    s2 = Settings.from_env({"LLM_PROVIDER": "groq", "LLM_API_KEY": "gsk_TOPSECRET"})
    assert "gsk_TOPSECRET" not in repr(s2) and "gsk_TOPSECRET" not in str(s2)
