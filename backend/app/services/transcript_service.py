from __future__ import annotations

from sqlalchemy.orm import Session

from backend.app.models.transcript import SpeakerMapping, TranscriptSegment
from backend.app.repositories import transcript_repo


def get_transcript(db: Session, instance_id: int) -> list[TranscriptSegment]:
    return transcript_repo.get_segments(db, instance_id)


def get_speakers(db: Session, instance_id: int) -> list[SpeakerMapping]:
    return transcript_repo.get_speaker_mappings(db, instance_id)


def rename_speaker(
    db: Session, instance_id: int, speaker_label: str, display_name: str
) -> SpeakerMapping:
    return transcript_repo.upsert_speaker_mapping(db, instance_id, speaker_label, display_name)
