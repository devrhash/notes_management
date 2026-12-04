"""Transcriber adapters: Deepgram (default), faster-whisper (local), and a fallback wrapper."""
from __future__ import annotations

import logging
import tempfile

import httpx

from app.interfaces import Transcriber, TranscriptionError

log = logging.getLogger(__name__)


class DeepgramTranscriber:
    URL = "https://api.deepgram.com/v1/listen"

    def __init__(self, api_key: str, model: str = "nova-3", language: str = "multi", timeout: float = 60.0,
                 client: httpx.Client | None = None):
        if not api_key:
            raise ValueError("DEEPGRAM_API_KEY is not set")
        self.api_key, self.model, self.language = api_key, model, language
        self.client = client or httpx.Client(timeout=timeout)

    def transcribe(self, audio: bytes, mime_type: str) -> str:
        params = {"model": self.model, "language": self.language, "smart_format": "true", "punctuate": "true"}
        headers = {"Authorization": f"Token {self.api_key}", "Content-Type": mime_type.split(";")[0]}
        try:
            r = self.client.post(self.URL, params=params, headers=headers, content=audio)
            r.raise_for_status()
            alt = r.json()["results"]["channels"][0]["alternatives"][0]
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
            raise TranscriptionError(f"Deepgram failed: {e}") from e
        return (alt.get("transcript") or "").strip()


class FasterWhisperTranscriber:
    """Runs on the server CPU. Needs: pip install faster-whisper, and ~2 GB RAM for medium."""

    def __init__(self, model: str = "medium", compute_type: str = "int8", language: str | None = None):
        self.model_name, self.compute_type = model, compute_type
        self.language = None if language in (None, "multi") else language
        self._model = None  # loaded on first use, so startup stays fast

    def _load(self):
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as e:
                raise TranscriptionError("faster-whisper is not installed: pip install faster-whisper") from e
            self._model = WhisperModel(self.model_name, device="cpu", compute_type=self.compute_type)
        return self._model

    def transcribe(self, audio: bytes, mime_type: str) -> str:
        model = self._load()
        with tempfile.NamedTemporaryFile(suffix=".ogg") as f:
            f.write(audio)
            f.flush()
            try:
                segments, _info = model.transcribe(f.name, language=self.language, vad_filter=True)
                return " ".join(s.text.strip() for s in segments).strip()
            except Exception as e:  # decoding or model errors
                raise TranscriptionError(f"faster-whisper failed: {e}") from e


class FallbackTranscriber:
    def __init__(self, primary: Transcriber, fallback: Transcriber):
        self.primary, self.fallback = primary, fallback

    def transcribe(self, audio: bytes, mime_type: str) -> str:
        try:
            return self.primary.transcribe(audio, mime_type)
        except TranscriptionError as e:
            log.warning("Primary transcriber failed, using fallback: %s", e)
            return self.fallback.transcribe(audio, mime_type)
