from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.exceptions import MeetingNotFoundError
from backend.app.schemas.transcript import (
    SpeakerMappingSchema,
    SpeakerRenameSchema,
    TranscriptSegmentSchema,
)
from backend.app.services import meeting_service, transcript_service

router = APIRouter(prefix="/api/v1/transcripts", tags=["transcripts"])


@router.get("/{instance_id}", response_model=list[TranscriptSegmentSchema])
async def get_transcript(
    instance_id: int, db: Session = Depends(get_db)
) -> list[TranscriptSegmentSchema]:
    try:
        meeting_service.get_instance(db, instance_id)
    except MeetingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return [
        TranscriptSegmentSchema.model_validate(s)
        for s in transcript_service.get_transcript(db, instance_id)
    ]


@router.get("/{instance_id}/speakers", response_model=list[SpeakerMappingSchema])
async def get_speakers(
    instance_id: int, db: Session = Depends(get_db)
) -> list[SpeakerMappingSchema]:
    return [
        SpeakerMappingSchema.model_validate(m)
        for m in transcript_service.get_speakers(db, instance_id)
    ]


@router.put("/{instance_id}/speakers/{speaker_label}", response_model=SpeakerMappingSchema)
async def rename_speaker(
    instance_id: int,
    speaker_label: str,
    body: SpeakerRenameSchema,
    db: Session = Depends(get_db),
) -> SpeakerMappingSchema:
    try:
        meeting_service.get_instance(db, instance_id)
    except MeetingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    mapping = transcript_service.rename_speaker(db, instance_id, speaker_label, body.display_name)
    return SpeakerMappingSchema.model_validate(mapping)
