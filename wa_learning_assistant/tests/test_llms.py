import json
from types import SimpleNamespace

import httpx
import pytest

from app.adapters.llms import ClaudeLLM, GeminiLLM, LLMFactory, OpenAILLM
from app.adapters.questionmakers import LLMQuestionMaker
from app.config import ProviderConfig, Secrets
from app.interfaces import LLMError, LLMUnavailable, QuestionsUnavailable
from app.registry import build_mind_mapper, build_question_maker

SCHEMA = {"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"], "additionalProperties": False}


# ---- The factory picks the provider -----------------------------------------------------------------------


def test_factory_picks_each_provider_with_its_own_key():
    secrets = Secrets(gemini_api_key="g", anthropic_api_key="c", openai_api_key="o")
    fake = object()  # a Claude client, so the test does not need network or the real SDK client
    assert isinstance(LLMFactory.create("gemini", {}, secrets), GeminiLLM)
    claude = LLMFactory.create("claude", {"model": "claude-test", "client": fake}, secrets)
    assert isinstance(claude, ClaudeLLM) and (claude.api_key, claude.model) == ("c", "claude-test")
    openai = LLMFactory.create("openai", {"model": "gpt-test"}, secrets)
    assert isinstance(openai, OpenAILLM) and openai.api_key == "o"


def test_factory_rejects_unknown_provider():
    with pytest.raises(ValueError, match="Unknown LLM provider 'nope'. Choices: gemini, claude, openai"):
        LLMFactory.create("nope", {}, Secrets())


def test_registry_gives_question_options_to_the_maker_and_the_rest_to_the_llm():
    cfg = ProviderConfig(provider="openai", model="gpt-test", max_per_chunk=3)
    maker = build_question_maker(cfg, Secrets(openai_api_key="o"))
    assert maker.max_per_chunk == 3 and isinstance(maker.llm, OpenAILLM) and maker.llm.model == "gpt-test"
    assert isinstance(build_mind_mapper(ProviderConfig(provider="claude"), Secrets()).llm, ClaudeLLM)


def test_missing_key_means_unavailable_for_every_provider():
    for llm in (GeminiLLM(""), ClaudeLLM(""), OpenAILLM("")):
        with pytest.raises(LLMUnavailable):
            llm.generate_json("i", "t", SCHEMA)
    with pytest.raises(QuestionsUnavailable):
        LLMQuestionMaker(OpenAILLM("")).generate("x")


# ---- Claude ------------------------------------------------------------------------------------------------


class FakeAnthropic:
    """Stands in for anthropic.Anthropic: records the call and returns a fixed reply."""

    def __init__(self, text='{"a": "yes"}', stop_reason="end_turn"):
        self.calls: list[dict] = []
        reply = SimpleNamespace(stop_reason=stop_reason, content=[SimpleNamespace(type="text", text=text)])
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: self.calls.append(kw) or reply))


def test_claude_sends_a_structured_output_request():
    client = FakeAnthropic()
    llm = ClaudeLLM("k", effort="low", client=client)
    assert llm.generate_json("rules", "note", SCHEMA) == {"a": "yes"}
    call = client.calls[0]
    assert call["model"] == "claude-opus-5-5" and call["system"] == "rules"
    assert call["messages"] == [{"role": "user", "content": "note"}]
    assert call["output_config"] == {"format": {"type": "json_schema", "schema": SCHEMA}, "effort": "low"}
    assert call["fallbacks"] == "default" and call["betas"] == ["server-side-fallback-2026-07-01"]


def test_claude_fallbacks_can_be_turned_off():
    client = FakeAnthropic()
    ClaudeLLM("k", fallbacks=None, client=client).generate_json("i", "t", SCHEMA)
    assert "fallbacks" not in client.calls[0] and "betas" not in client.calls[0]


@pytest.mark.parametrize("reply", [FakeAnthropic(stop_reason="refusal"), FakeAnthropic(stop_reason="max_tokens"),
                                   FakeAnthropic(text="not json"), FakeAnthropic(text="[1]")])
def test_claude_errors(reply):
    with pytest.raises(LLMError):
        ClaudeLLM("k", client=reply).generate_json("i", "t", SCHEMA)


# ---- OpenAI ------------------------------------------------------------------------------------------------


def _openai(handler) -> OpenAILLM:
    return OpenAILLM("key", model="gpt-test", client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_openai_sends_a_strict_json_schema_request():
    seen = {}

    def handler(request: httpx.Request):
        seen["url"], seen["auth"] = str(request.url), request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"a": "yes"}', "refusal": None}}]})

    assert _openai(handler).generate_json("rules", "note", SCHEMA) == {"a": "yes"}
    assert seen["url"] == "https://api.openai.com/v1/chat/completions" and seen["auth"] == "Bearer key"
    body = seen["body"]
    assert body["model"] == "gpt-test" and body["messages"][0] == {"role": "system", "content": "rules"}
    assert body["response_format"]["json_schema"] == {"name": "reply", "schema": SCHEMA, "strict": True}


@pytest.mark.parametrize("response", [
    httpx.Response(429, json={"error": "quota"}),
    httpx.Response(200, json={"choices": [{"message": {"content": None, "refusal": "no"}}]}),
    httpx.Response(200, json={"choices": [{"message": {"content": "not json"}}]}),
    httpx.Response(200, json={"choices": []}),
])
def test_openai_errors(response):
    with pytest.raises(LLMError):
        _openai(lambda r: response).generate_json("i", "t", SCHEMA)


def test_openai_base_url_for_compatible_servers():
    assert OpenAILLM("k", base_url="http://localhost:8000/v1/").url == "http://localhost:8000/v1/chat/completions"
