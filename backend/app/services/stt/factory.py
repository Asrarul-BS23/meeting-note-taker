from __future__ import annotations

import json

from backend.app.exceptions import NoActiveSTTConfigError
from backend.app.models.app_config import STTConfig
from backend.app.services.stt.base import STTProvider
from backend.app.services.stt.cloud import CloudSTTProvider
from backend.app.services.stt.whisper_local import WhisperLocalProvider


def stt_factory(config: STTConfig) -> STTProvider:
    cfg = json.loads(config.config_json)

    if config.provider_type == "whisper-local":
        return WhisperLocalProvider(model_size=cfg.get("model_size", "base"))
    if config.provider_type in {"deepgram", "assemblyai", "google"}:
        return CloudSTTProvider(provider=config.provider_type, api_key=cfg["api_key"])

    raise NoActiveSTTConfigError(f"Unknown STT provider_type: {config.provider_type}")
