"""One call to the Gemini API that must return JSON in a fixed form (a response schema)."""
from __future__ import annotations

import json
from typing import Any

import httpx

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiError(Exception):
    pass


def generate_json(client: httpx.Client, api_key: str, model: str, instructions: str, text: str,
                  schema: dict[str, Any], temperature: float = 0.2) -> dict[str, Any]:
    """Send the instructions and the text; return the parsed JSON reply. Raise GeminiError on any failure."""
    body = {
        "systemInstruction": {"parts": [{"text": instructions}]},
        "contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": {"responseMimeType": "application/json", "responseSchema": schema,
                             "temperature": temperature},
    }
    try:
        r = client.post(URL.format(model=model), json=body, headers={"x-goog-api-key": api_key})
        r.raise_for_status()
        parts = r.json()["candidates"][0]["content"]["parts"]
        data = json.loads("".join(p.get("text", "") for p in parts))
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as e:
        raise GeminiError(str(e)) from e
    if not isinstance(data, dict):
        raise GeminiError("The reply is not a JSON object")
    return data
