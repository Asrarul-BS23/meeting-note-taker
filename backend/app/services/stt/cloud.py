from __future__ import annotations

import io
import logging
import wave

import numpy as np

from backend.app.services.stt.base import STTProvider, STTSegment

logger = logging.getLogger(__name__)

SUPPORTED_PROVIDERS = {"deepgram", "assemblyai", "google"}


class CloudSTTProvider(STTProvider):
    def __init__(self, provider: str, api_key: str) -> None:
        if provider not in SUPPORTED_PROVIDERS:
            raise ValueError(f"Unsupported STT provider: {provider}")
        self._provider = provider
        self._api_key = api_key

    def _to_wav_bytes(self, audio: np.ndarray, sample_rate: int) -> bytes:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes((audio * 32767).astype(np.int16).tobytes())
        return buf.getvalue()

    def transcribe(self, audio: np.ndarray, sample_rate: int) -> list[STTSegment]:
        wav_bytes = self._to_wav_bytes(audio, sample_rate)
        if self._provider == "deepgram":
            return self._transcribe_deepgram(wav_bytes)
        raise NotImplementedError(f"Cloud STT provider '{self._provider}' not yet implemented")

    def _transcribe_deepgram(self, wav_bytes: bytes) -> list[STTSegment]:
        import httpx

        headers = {"Authorization": f"Token {self._api_key}", "Content-Type": "audio/wav"}
        resp = httpx.post(
            "https://api.deepgram.com/v1/listen",
            headers=headers,
            params={"punctuate": "true", "utterances": "true"},
            content=wav_bytes,
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        return [
            STTSegment(
                text=utt["transcript"],
                start_ms=int(utt["start"] * 1000),
                end_ms=int(utt["end"] * 1000),
            )
            for utt in data.get("results", {}).get("utterances", [])
        ]
