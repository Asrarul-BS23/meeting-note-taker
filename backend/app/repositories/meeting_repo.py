from __future__ import annotations

from datetime import date, datetime

from sqlalchemy.orm import Session

from backend.app.models.meeting import Meeting, MeetingInstance


def get_all(db: Session) -> list[Meeting]:
    return db.query(Meeting).order_by(Meeting.scheduled_time).all()


def get_by_id(db: Session, meeting_id: int) -> Meeting | None:
    return db.get(Meeting, meeting_id)


def create(
    db: Session,
    name: str,
    scheduled_time: datetime,
    recurrence_type: str,
    recurrence_days: str | None,
) -> Meeting:
    meeting = Meeting(
        name=name,
        scheduled_time=scheduled_time,
        recurrence_type=recurrence_type,
        recurrence_days=recurrence_days,
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return meeting


def update(db: Session, meeting: Meeting, **kwargs: object) -> Meeting:
    for key, value in kwargs.items():
        setattr(meeting, key, value)
    db.commit()
    db.refresh(meeting)
    return meeting


def delete(db: Session, meeting: Meeting) -> None:
    db.delete(meeting)
    db.commit()


def get_instances_by_meeting(db: Session, meeting_id: int) -> list[MeetingInstance]:
    return (
        db.query(MeetingInstance)
        .filter_by(meeting_id=meeting_id)
        .order_by(MeetingInstance.instance_date.desc())
        .all()
    )


def get_instance_by_id(db: Session, instance_id: int) -> MeetingInstance | None:
    return db.get(MeetingInstance, instance_id)


def get_instance_for_today(db: Session, meeting_id: int) -> MeetingInstance | None:
    return (
        db.query(MeetingInstance)
        .filter_by(meeting_id=meeting_id, instance_date=date.today())
        .first()
    )


def create_instance(db: Session, meeting_id: int, instance_date: date) -> MeetingInstance:
    instance = MeetingInstance(
        meeting_id=meeting_id,
        instance_date=instance_date,
        status="scheduled",
    )
    db.add(instance)
    db.commit()
    db.refresh(instance)
    return instance


def get_today_instances(db: Session) -> list[MeetingInstance]:
    return db.query(MeetingInstance).filter_by(instance_date=date.today()).all()


def get_all_instances(db: Session) -> list[MeetingInstance]:
    """All instances across all meetings, newest first, with meeting eagerly loaded."""
    from sqlalchemy.orm import joinedload

    return (
        db.query(MeetingInstance)
        .options(joinedload(MeetingInstance.meeting))
        .order_by(MeetingInstance.instance_date.desc(), MeetingInstance.started_at.desc())
        .all()
    )


def update_instance(db: Session, instance: MeetingInstance, **kwargs: object) -> MeetingInstance:
    for key, value in kwargs.items():
        setattr(instance, key, value)
    db.commit()
    db.refresh(instance)
    return instance
