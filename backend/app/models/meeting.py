from __future__ import annotations

from datetime import date, datetime, time

from sqlalchemy import DATE, TIME, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base


class Meeting(Base):
    __tablename__ = "meetings"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    scheduled_time: Mapped[time] = mapped_column(TIME, nullable=False)
    recurrence_type: Mapped[str] = mapped_column(String(20), nullable=False)
    recurrence_days: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.getutcdate()
    )

    instances: Mapped[list[MeetingInstance]] = relationship(
        "MeetingInstance", back_populates="meeting", cascade="all, delete-orphan"
    )


class MeetingInstance(Base):
    __tablename__ = "meeting_instances"

    id: Mapped[int] = mapped_column(primary_key=True)
    meeting_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False
    )
    instance_date: Mapped[date] = mapped_column(DATE, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="scheduled")
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    meeting: Mapped[Meeting] = relationship("Meeting", back_populates="instances")
    segments: Mapped[list["TranscriptSegment"]] = relationship(
        "TranscriptSegment", back_populates="instance", cascade="all, delete-orphan"
    )
    speaker_mappings: Mapped[list["SpeakerMapping"]] = relationship(
        "SpeakerMapping", back_populates="instance", cascade="all, delete-orphan"
    )
    summaries: Mapped[list["Summary"]] = relationship(
        "Summary", back_populates="instance", cascade="all, delete-orphan"
    )

