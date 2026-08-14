from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from backend.app.models.summary import Summary


def get_latest(db: Session, instance_id: int) -> Summary | None:
    return (
        db.query(Summary)
        .filter_by(instance_id=instance_id)
        .order_by(Summary.generated_at.desc())
        .first()
    )


def get_all(db: Session, instance_id: int) -> list[Summary]:
    return (
        db.query(Summary)
        .filter_by(instance_id=instance_id)
        .order_by(Summary.generated_at.desc())
        .all()
    )


def create(db: Session, instance_id: int, content: str, generated_by: str) -> Summary:
    summary = Summary(
        instance_id=instance_id,
        content=content,
        generated_by=generated_by,
        generated_at=datetime.utcnow(),
    )
    db.add(summary)
    db.commit()
    db.refresh(summary)
    return summary


def update_content(db: Session, summary: Summary, content: str) -> Summary:
    summary.content = content
    db.commit()
    db.refresh(summary)
    return summary
