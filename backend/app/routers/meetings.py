from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.exceptions import MeetingNotFoundError
from backend.app.schemas.meeting import (
    MeetingCreateSchema,
    MeetingInstanceSchema,
    MeetingSchema,
    MeetingUpdateSchema,
)
from backend.app.services import meeting_service

router = APIRouter(prefix="/api/v1/meetings", tags=["meetings"])


@router.get("/", response_model=list[MeetingSchema])
async def list_meetings(db: Session = Depends(get_db)) -> list[MeetingSchema]:
    return [MeetingSchema.model_validate(m) for m in meeting_service.list_meetings(db)]


@router.post("/", response_model=MeetingSchema, status_code=201)
async def create_meeting(
    body: MeetingCreateSchema, db: Session = Depends(get_db)
) -> MeetingSchema:
    meeting = meeting_service.create_meeting(
        db,
        name=body.name,
        scheduled_time=body.scheduled_time,
        recurrence_type=body.recurrence_type,
        recurrence_days=body.recurrence_days,
    )
    return MeetingSchema.model_validate(meeting)


@router.get("/instances/all", response_model=list[MeetingInstanceSchema])
async def list_all_instances(db: Session = Depends(get_db)) -> list[MeetingInstanceSchema]:
    return [
        MeetingInstanceSchema.model_validate(i)
        for i in meeting_service.list_all_instances(db)
    ]


@router.get("/instances/today", response_model=list[MeetingInstanceSchema])
async def list_today_instances(db: Session = Depends(get_db)) -> list[MeetingInstanceSchema]:
    return [
        MeetingInstanceSchema.model_validate(i)
        for i in meeting_service.list_today_instances(db)
    ]


@router.get("/{meeting_id}", response_model=MeetingSchema)
async def get_meeting(meeting_id: int, db: Session = Depends(get_db)) -> MeetingSchema:
    try:
        meeting = meeting_service.get_meeting(db, meeting_id)
    except MeetingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return MeetingSchema.model_validate(meeting)


@router.patch("/{meeting_id}", response_model=MeetingSchema)
async def update_meeting(
    meeting_id: int, body: MeetingUpdateSchema, db: Session = Depends(get_db)
) -> MeetingSchema:
    try:
        meeting = meeting_service.update_meeting(db, meeting_id, **body.model_dump(exclude_none=True))
    except MeetingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return MeetingSchema.model_validate(meeting)


@router.delete("/{meeting_id}", status_code=204, response_class=Response)
async def delete_meeting(meeting_id: int, db: Session = Depends(get_db)) -> Response:
    try:
        meeting_service.delete_meeting(db, meeting_id)
    except MeetingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return Response(status_code=204)


@router.get("/{meeting_id}/instances", response_model=list[MeetingInstanceSchema])
async def list_instances(
    meeting_id: int, db: Session = Depends(get_db)
) -> list[MeetingInstanceSchema]:
    try:
        instances = meeting_service.list_instances(db, meeting_id)
    except MeetingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return [MeetingInstanceSchema.model_validate(i) for i in instances]
