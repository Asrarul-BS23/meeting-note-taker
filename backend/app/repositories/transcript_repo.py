from __future__ import annotations

from sqlalchemy.orm import Session

from backend.app.models.transcript import SpeakerMapping, TranscriptSegment


def get_segments(db: Session, instance_id: int) -> list[TranscriptSegment]:
    return (
        db.query(TranscriptSegment)
        .filter_by(instance_id=instance_id)
        .order_by(TranscriptSegment.segment_start_ms)
        .all()
    )


def save_segment(
    db: Session,
    instance_id: int,
    speaker_label: str,
    speaker_name: str,
    text: str,
    start_ms: int,
    end_ms: int,
) -> TranscriptSegment:
    seg = TranscriptSegment(
        instance_id=instance_id,
        speaker_label=speaker_label,
        speaker_name=speaker_name,
        text=text,
        segment_start_ms=start_ms,
        segment_end_ms=end_ms,
    )
    db.add(seg)
    db.commit()
    db.refresh(seg)
    return seg


def get_speaker_mappings(db: Session, instance_id: int) -> list[SpeakerMapping]:
    return db.query(SpeakerMapping).filter_by(instance_id=instance_id).all()


def get_speaker_mapping(
    db: Session, instance_id: int, speaker_label: str
) -> SpeakerMapping | None:
    return (
        db.query(SpeakerMapping)
        .filter_by(instance_id=instance_id, speaker_label=speaker_label)
        .first()
    )


def upsert_speaker_mapping(
    db: Session, instance_id: int, speaker_label: str, display_name: str
) -> SpeakerMapping:
    mapping = get_speaker_mapping(db, instance_id, speaker_label)
    if mapping is None:
        mapping = SpeakerMapping(
            instance_id=instance_id,
            speaker_label=speaker_label,
            display_name=display_name,
        )
        db.add(mapping)
    else:
        mapping.display_name = display_name

    db.query(TranscriptSegment).filter_by(
        instance_id=instance_id, speaker_label=speaker_label
    ).update({"speaker_name": display_name})

    db.commit()
    db.refresh(mapping)
    return mapping
