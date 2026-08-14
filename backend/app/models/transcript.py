from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base


class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"

    id: Mapped[int] = mapped_column(primary_key=True)
    instance_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("meeting_instances.id", ondelete="CASCADE"), nullable=False
    )
    speaker_label: Mapped[str] = mapped_column(String(20), nullable=False)
    speaker_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    segment_start_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    segment_end_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.getutcdate()
    )

    instance: Mapped["MeetingInstance"] = relationship(
        "MeetingInstance", back_populates="segments"
    )


class SpeakerMapping(Base):
    __tablename__ = "speaker_mappings"

    id: Mapped[int] = mapped_column(primary_key=True)
    instance_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("meeting_instances.id", ondelete="CASCADE"), nullable=False
    )
    speaker_label: Mapped[str] = mapped_column(String(20), nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)

    instance: Mapped["MeetingInstance"] = relationship(
        "MeetingInstance", back_populates="speaker_mappings"
    )

