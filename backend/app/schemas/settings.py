from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class LLMConfigSchema(BaseModel):
    id: int
    provider_type: str
    config_json: str
    prompt_template: str
    is_active: bool
    updated_at: datetime

    model_config = {"from_attributes": True}


class LLMConfigUpdateSchema(BaseModel):
    provider_type: str
    config_json: str
    prompt_template: str


class STTConfigSchema(BaseModel):
    id: int
    provider_type: str
    config_json: str
    is_active: bool
    updated_at: datetime

    model_config = {"from_attributes": True}


class STTConfigUpdateSchema(BaseModel):
    provider_type: str
    config_json: str


class AudioDeviceSchema(BaseModel):
    index: int
    name: str
    max_input_channels: int
    is_loopback: bool
    default_sample_rate: float


class AudioConfigSchema(BaseModel):
    mic_device_index: int | None
    loopback_device_index: int | None
    mic_gain: float


class AudioConfigUpdateSchema(BaseModel):
    mic_device_index: int | None = None
    loopback_device_index: int | None = None
    mic_gain: float = 3.0
