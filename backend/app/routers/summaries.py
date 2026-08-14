from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.exceptions import MeetingNotFoundError, NoActiveLLMConfigError
from backend.app.schemas.summary import SummarySchema
from backend.app.services import meeting_service, summary_service

router = APIRouter(prefix="/api/v1/summaries", tags=["summaries"])


@router.get("/{instance_id}", response_model=SummarySchema | None)
async def get_latest_summary(
    instance_id: int, db: Session = Depends(get_db)
) -> SummarySchema | None:
    summary = summary_service.get_latest(db, instance_id)
    return SummarySchema.model_validate(summary) if summary else None


@router.get("/{instance_id}/all", response_model=list[SummarySchema])
async def list_summaries(
    instance_id: int, db: Session = Depends(get_db)
) -> list[SummarySchema]:
    return [
        SummarySchema.model_validate(s) for s in summary_service.list_all(db, instance_id)
    ]


@router.post("/{instance_id}/regenerate", status_code=202)
async def regenerate_summary(
    instance_id: int, db: Session = Depends(get_db)
) -> dict:
    try:
        meeting_service.get_instance(db, instance_id)
        summary_service.start_regeneration(instance_id, db)
    except MeetingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except NoActiveLLMConfigError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"message": "Summarization started", "instance_id": instance_id}
