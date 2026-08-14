from __future__ import annotations

import json

from sqlalchemy.orm import Session

from backend.app.config import settings as app_settings
from backend.app.models.app_config import LLMConfig, STTConfig
from backend.app.repositories import config_repo

_AUDIO_KEY = "audio_config"

_ALLOWED_LLM = {"claude-cli", "ollama", "cloud"}
_ALLOWED_STT = {"whisper-local", "deepgram", "assemblyai", "google"}


def get_active_llm(db: Session) -> LLMConfig | None:
    return config_repo.get_active_llm(db)


def upsert_llm(
    db: Session,
    provider_type: str,
    config_json: str,
    prompt_template: str | None,
) -> LLMConfig:
    if provider_type not in _ALLOWED_LLM:
        raise ValueError(f"provider_type must be one of {_ALLOWED_LLM}")
    return config_repo.upsert_llm(db, provider_type, config_json, prompt_template)


def get_active_stt(db: Session) -> STTConfig | None:
    return config_repo.get_active_stt(db)


def upsert_stt(db: Session, provider_type: str, config_json: str) -> STTConfig:
    if provider_type not in _ALLOWED_STT:
        raise ValueError(f"provider_type must be one of {_ALLOWED_STT}")
    return config_repo.upsert_stt(db, provider_type, config_json)


async def list_ollama_models(base_url: str) -> list[str]:
    from backend.app.services.llm.ollama import OllamaProvider

    provider = OllamaProvider(base_url=base_url, model="")
    return await provider.list_models()


def get_audio_config(db: Session) -> dict:
    raw = config_repo.get_setting(db, _AUDIO_KEY)
    if raw:
        return json.loads(raw)
    return {
        "mic_device_index": app_settings.audio_mic_device_index,
        "loopback_device_index": app_settings.audio_loopback_device_index,
        "mic_gain": app_settings.audio_mic_gain,
    }


def save_audio_config(
    db: Session,
    mic_device_index: int | None,
    loopback_device_index: int | None,
    mic_gain: float,
) -> dict:
    cfg = {
        "mic_device_index": mic_device_index,
        "loopback_device_index": loopback_device_index,
        "mic_gain": mic_gain,
    }
    config_repo.set_setting(db, _AUDIO_KEY, json.dumps(cfg))
    return cfg
