from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.settings import (
    AudioConfigSchema,
    AudioConfigUpdateSchema,
    AudioDeviceSchema,
    LLMConfigSchema,
    LLMConfigUpdateSchema,
    STTConfigSchema,
    STTConfigUpdateSchema,
)
from backend.app.services import settings_service
from backend.app.services.audio import list_audio_devices

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


@router.get("/llm", response_model=LLMConfigSchema | None)
async def get_active_llm(db: Session = Depends(get_db)) -> LLMConfigSchema | None:
    cfg = settings_service.get_active_llm(db)
    return LLMConfigSchema.model_validate(cfg) if cfg else None


@router.put("/llm", response_model=LLMConfigSchema)
async def upsert_llm_config(
    body: LLMConfigUpdateSchema, db: Session = Depends(get_db)
) -> LLMConfigSchema:
    try:
        cfg = settings_service.upsert_llm(db, body.provider_type, body.config_json, body.prompt_template)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return LLMConfigSchema.model_validate(cfg)


@router.get("/stt", response_model=STTConfigSchema | None)
async def get_active_stt(db: Session = Depends(get_db)) -> STTConfigSchema | None:
    cfg = settings_service.get_active_stt(db)
    return STTConfigSchema.model_validate(cfg) if cfg else None


@router.put("/stt", response_model=STTConfigSchema)
async def upsert_stt_config(
    body: STTConfigUpdateSchema, db: Session = Depends(get_db)
) -> STTConfigSchema:
    try:
        cfg = settings_service.upsert_stt(db, body.provider_type, body.config_json)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return STTConfigSchema.model_validate(cfg)


@router.get("/audio-devices", response_model=list[AudioDeviceSchema])
async def get_audio_devices() -> list[AudioDeviceSchema]:
    return [
        AudioDeviceSchema(
            index=d["index"],
            name=d["name"],
            max_input_channels=d["max_input_channels"],
            is_loopback=d["is_loopback"],
            default_sample_rate=d["default_sample_rate"],
        )
        for d in list_audio_devices()
    ]


@router.get("/audio-config", response_model=AudioConfigSchema)
async def get_audio_config(db: Session = Depends(get_db)) -> AudioConfigSchema:
    cfg = settings_service.get_audio_config(db)
    return AudioConfigSchema(**cfg)


@router.put("/audio-config", response_model=AudioConfigSchema)
async def save_audio_config(
    body: AudioConfigUpdateSchema, db: Session = Depends(get_db)
) -> AudioConfigSchema:
    cfg = settings_service.save_audio_config(
        db,
        mic_device_index=body.mic_device_index,
        loopback_device_index=body.loopback_device_index,
        mic_gain=body.mic_gain,
    )
    return AudioConfigSchema(**cfg)


@router.get("/test-mic")
async def test_mic(db: Session = Depends(get_db)) -> dict:
    """Capture 2 seconds from the configured mic and return RMS. Use to verify audio capture works."""
    import asyncio

    import numpy as np

    from backend.app.services.audio import AudioCapture

    cfg = settings_service.get_audio_config(db)
    audio = AudioCapture(
        mic_device_index=cfg.get("mic_device_index"),
        loopback_device_index=None,
        mic_gain=cfg.get("mic_gain", 3.0),
    )
    audio.start()
    await asyncio.sleep(2.0)
    chunk = audio.get_mic_chunk()
    audio.stop()
    if chunk is None:
        return {"rms": 0.0, "status": "no audio captured in 2s — mic may not be recording"}
    rms = float(np.sqrt(np.mean(chunk.astype(np.float32) ** 2)))
    status = "ok" if rms > 0.01 else ("quiet" if rms > 0.001 else "silent")
    return {
        "rms": round(rms, 5),
        "status": status,
        "mic_device_index": cfg.get("mic_device_index"),
        "mic_gain": cfg.get("mic_gain"),
        "note": "rms > 0.01 = good for speech detection",
    }


@router.get("/ollama/models")
async def list_ollama_models() -> dict:
    from backend.app.config import settings

    try:
        models = await settings_service.list_ollama_models(settings.ollama_base_url)
        return {"models": models}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Could not reach Ollama: {exc}")
