from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class TranscriptSegmentSchema(BaseModel):
    id: int
    instance_id: int
    speaker_label: str
    speaker_name: str | None
    text: str
    segment_start_ms: int
    segment_end_ms: int
    created_at: datetime

    model_config = {"from_attributes": True}


class SpeakerRenameSchema(BaseModel):
    display_name: str


class SpeakerMappingSchema(BaseModel):
    id: int
    instance_id: int
    speaker_label: str
    display_name: str

    model_config = {"from_attributes": True}
