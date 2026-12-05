"""LLM adapters: Google Gemini, Anthropic Claude and OpenAI. Each one sends instructions and a text and returns
a JSON object of a fixed form (a JSON Schema). LLMFactory picks the adapter from the provider name in config.yaml.

The schemas are standard JSON Schema with "additionalProperties": false and every property in "required",
because the strict modes of Claude and OpenAI need that. The Gemini adapter changes them to its own form."""
from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, ClassVar

import httpx

from app.config import ProviderConfig, Secrets
from app.interfaces import LLM, LLMError, LLMUnavailable


def _as_object(raw: str, provider: str) -> dict[str, Any]:
    try:
        data = json.loads(raw)
    except ValueError as e:
        raise LLMError(f"{provider} reply is not JSON: {e}") from e
    if not isinstance(data, dict):
        raise LLMError(f"{provider} reply is not a JSON object")
    return data


class GeminiLLM:
    URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash", temperature: float = 0.2,
                 timeout: float = 90.0, client: httpx.Client | None = None):
        self.api_key, self.model, self.temperature = api_key, model, temperature
        self.client = client or httpx.Client(timeout=timeout)

    @classmethod
    def schema(cls, node: Any) -> Any:
        """Gemini's responseSchema uses upper-case type names and does not accept additionalProperties."""
        if isinstance(node, list):
            return [cls.schema(x) for x in node]
        if not isinstance(node, dict):
            return node
        return {k: (v.upper() if k == "type" and isinstance(v, str) else cls.schema(v))
                for k, v in node.items() if k != "additionalProperties"}

    def generate_json(self, instructions: str, text: str, schema: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise LLMUnavailable("GEMINI_API_KEY is not set on the server")
        body = {
            "systemInstruction": {"parts": [{"text": instructions}]},
            "contents": [{"role": "user", "parts": [{"text": text}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseSchema": self.schema(schema),
                                 "temperature": self.temperature},
        }
        try:
            r = self.client.post(self.URL.format(model=self.model), json=body,
                                 headers={"x-goog-api-key": self.api_key})
            r.raise_for_status()
            parts = r.json()["candidates"][0]["content"]["parts"]
            raw = "".join(p.get("text", "") for p in parts)
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as e:
            raise LLMError(f"Gemini failed: {e}") from e
        return _as_object(raw, "Gemini")


class ClaudeLLM:
    """Anthropic Claude through the official SDK (pip install anthropic). Structured outputs
    (output_config.format) make the reply match the schema. Server-side fallbacks are on by default:
    when the model declines a request, the API runs it again on a fallback model in the same call."""

    def __init__(self, api_key: str, model: str = "claude-opus-5-5", max_tokens: int = 16000,
                 effort: str | None = None, fallbacks: str | None = "default", timeout: float = 120.0,
                 client: Any = None):
        self.api_key, self.model, self.max_tokens = api_key, model, max_tokens
        self.effort, self.fallbacks = effort, fallbacks
        self.client = client
        if client is None and api_key:
            import anthropic

            self.client = anthropic.Anthropic(api_key=api_key, timeout=timeout)

    def generate_json(self, instructions: str, text: str, schema: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise LLMUnavailable("ANTHROPIC_API_KEY is not set on the server")
        import anthropic

        output_config: dict[str, Any] = {"format": {"type": "json_schema", "schema": schema}}
        if self.effort:
            output_config["effort"] = self.effort
        extra: dict[str, Any] = {}
        if self.fallbacks:
            extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": self.fallbacks}
        try:
            response = self.client.beta.messages.create(
                model=self.model, max_tokens=self.max_tokens, system=instructions,
                messages=[{"role": "user", "content": text}], output_config=output_config, **extra)
        except anthropic.APIError as e:
            raise LLMError(f"Claude failed: {e}") from e
        if response.stop_reason == "refusal":
            raise LLMError("Claude declined this request")
        if response.stop_reason == "max_tokens":
            raise LLMError("Claude reply is too long (max_tokens)")
        raw = "".join(b.text for b in response.content if b.type == "text")
        return _as_object(raw, "Claude")


class OpenAILLM:
    """OpenAI Chat Completions with a strict JSON Schema response format."""

    URL = "https://api.openai.com/v1/chat/completions"

    def __init__(self, api_key: str, model: str = "gpt-5-mini", base_url: str = "", timeout: float = 120.0,
                 client: httpx.Client | None = None):
        self.api_key, self.model = api_key, model
        self.url = (base_url.rstrip("/") + "/chat/completions") if base_url else self.URL
        self.client = client or httpx.Client(timeout=timeout)

    def generate_json(self, instructions: str, text: str, schema: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise LLMUnavailable("OPENAI_API_KEY is not set on the server")
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": instructions}, {"role": "user", "content": text}],
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "reply", "schema": schema, "strict": True}},
        }
        try:
            r = self.client.post(self.url, json=body, headers={"Authorization": f"Bearer {self.api_key}"})
            r.raise_for_status()
            message = r.json()["choices"][0]["message"]
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as e:
            raise LLMError(f"OpenAI failed: {e}") from e
        if message.get("refusal"):
            raise LLMError(f"OpenAI declined this request: {message['refusal']}")
        return _as_object(message.get("content") or "", "OpenAI")


Factory = Callable[[dict[str, Any], Secrets], LLM]


class LLMFactory:
    """Picks the LLM adapter from the provider name. Add a provider: one adapter class + one entry here."""

    PROVIDERS: ClassVar[dict[str, Factory]] = {
        "gemini": lambda o, s: GeminiLLM(api_key=s.gemini_api_key, **o),
        "claude": lambda o, s: ClaudeLLM(api_key=s.anthropic_api_key, **o),
        "openai": lambda o, s: OpenAILLM(api_key=s.openai_api_key, **o),
    }

    @classmethod
    def create(cls, provider: str, options: dict[str, Any], secrets: Secrets) -> LLM:
        try:
            factory = cls.PROVIDERS[provider]
        except KeyError:
            raise ValueError(f"Unknown LLM provider '{provider}'. Choices: {', '.join(cls.PROVIDERS)}") from None
        return factory(options, secrets)

    @classmethod
    def from_config(cls, cfg: ProviderConfig, secrets: Secrets, skip: tuple[str, ...] = ()) -> LLM:
        """skip: option names that belong to the caller (for example max_per_chunk), not to the LLM."""
        options = {k: v for k, v in cfg.options().items() if k not in skip}
        return cls.create(cfg.provider, options, secrets)
