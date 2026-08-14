from __future__ import annotations

from datetime import date, datetime

from sqlalchemy.orm import Session

from backend.app.exceptions import MeetingNotFoundError
from backend.app.models.meeting import Meeting, MeetingInstance
from backend.app.repositories import meeting_repo


def list_meetings(db: Session) -> list[Meeting]:
    return meeting_repo.get_all(db)


def get_meeting(db: Session, meeting_id: int) -> Meeting:
    meeting = meeting_repo.get_by_id(db, meeting_id)
    if meeting is None:
        raise MeetingNotFoundError(f"Meeting {meeting_id} not found")
    return meeting


def create_meeting(
    db: Session,
    name: str,
    scheduled_time: datetime,
    recurrence_type: str,
    recurrence_days: str | None,
) -> Meeting:
    return meeting_repo.create(
        db,
        name=name,
        scheduled_time=scheduled_time,
        recurrence_type=recurrence_type,
        recurrence_days=recurrence_days,
    )


def update_meeting(db: Session, meeting_id: int, **kwargs: object) -> Meeting:
    meeting = get_meeting(db, meeting_id)
    return meeting_repo.update(db, meeting, **kwargs)


def delete_meeting(db: Session, meeting_id: int) -> None:
    meeting = get_meeting(db, meeting_id)
    meeting_repo.delete(db, meeting)


def list_instances(db: Session, meeting_id: int) -> list[MeetingInstance]:
    get_meeting(db, meeting_id)
    return meeting_repo.get_instances_by_meeting(db, meeting_id)


def list_today_instances(db: Session) -> list[MeetingInstance]:
    return meeting_repo.get_today_instances(db)


def list_all_instances(db: Session) -> list[MeetingInstance]:
    return meeting_repo.get_all_instances(db)


def get_instance(db: Session, instance_id: int) -> MeetingInstance:
    instance = meeting_repo.get_instance_by_id(db, instance_id)
    if instance is None:
        raise MeetingNotFoundError(f"Meeting instance {instance_id} not found")
    return instance


def resolve_or_create_instance(db: Session, meeting_id: int) -> MeetingInstance:
    instance = meeting_repo.get_instance_for_today(db, meeting_id)
    if instance is None:
        instance = meeting_repo.create_instance(db, meeting_id, date.today())
    return instance
