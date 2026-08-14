from __future__ import annotations

from datetime import date, datetime, time

from pydantic import BaseModel, field_validator


class MeetingCreateSchema(BaseModel):
    name: str
    scheduled_time: time
    recurrence_type: str
    recurrence_days: str | None = None

    @field_validator("recurrence_type")
    @classmethod
    def validate_recurrence(cls, v: str) -> str:
        allowed = {"none", "daily", "weekly", "biweekly", "monthly"}
        if v not in allowed:
            raise ValueError(f"recurrence_type must be one of {allowed}")
        return v


class MeetingUpdateSchema(BaseModel):
    name: str | None = None
    scheduled_time: time | None = None
    recurrence_type: str | None = None
    recurrence_days: str | None = None


class MeetingSchema(BaseModel):
    id: int
    name: str
    scheduled_time: time
    recurrence_type: str
    recurrence_days: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class MeetingInstanceSchema(BaseModel):
    id: int
    meeting_id: int
    instance_date: date
    status: str
    started_at: datetime | None
    ended_at: datetime | None
    meeting: MeetingSchema | None = None

    model_config = {"from_attributes": True}
